"""Warehouse coverage and deterministic stock recommendations."""
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..errors import Problem, missing

# Routes explicitly approved by the synthetic enterprise transfer policy.
DEMO_ROUTES = {("plant-a","plant-b"), ("plant-a","plant-c"), ("plant-b","plant-a"),
               ("plant-b","plant-c"), ("plant-c","plant-a"), ("plant-c","plant-b")}


def active(reader, collection, key):
    row = reader.get(collection, key)
    if not row or row.get("active") is not True:
        raise missing()
    return row


def asset(reader, key, plant):
    row = reader.get("equipment", key)
    if not row or row["plant_id"] != plant or row["status"] == "retired":
        raise missing()
    return row


@dataclass
class Inventory:
    max_age: timedelta

    def catalog(self, reader, plant_id):
        equipment = {key for key,row in reader.query("equipment",plant_id=plant_id) if row["status"] != "retired"}
        suppliers = {key:row["name"] for key,row in reader.query("suppliers",active=True)}
        parts = {key:row for key,row in reader.query("parts",active=True)}
        fits = {key:[] for key in parts}
        alternatives = {key:{} for key in parts}
        for _,row in reader.query("equipment_parts",active=True):
            if row["equipment_id"] in equipment and row["part_id"] in fits:
                fits[row["part_id"]].append(row["equipment_id"])
        for _,row in reader.query("compatible_parts",status="approved"):
            primary, replacement, asset = row["primary_part_id"],row["alternative_part_id"],row["equipment_id"]
            if primary in parts and replacement in parts and asset in fits[primary] and asset in fits[replacement]:
                alternatives[primary].setdefault(asset,[]).append(replacement)
        return {
            "warehouses":[{"id":key,"name":row["name"]} for key,row in sorted(reader.query("warehouses",plant_id=plant_id,active=True))],
            "parts":[{"id":key,"name":row["name"],"sku":row["sku"],"unit":row["unit"],"equipment_ids":sorted(fits[key]),
                      "alternatives":{asset:sorted(ids) for asset,ids in alternatives[key].items()},
                      "suppliers":[{"id":supplier,"name":suppliers[supplier]} for supplier in row["supplier_ids"] if supplier in suppliers]}
                     for key,row in sorted(parts.items())],
        }

    def available(self, row, now):
        observed = row.get("observed_at")
        on_hand, reserved = row.get("on_hand"), row.get("reserved")
        if (type(on_hand) is int and type(reserved) is int and 0 <= reserved <= on_hand
                and isinstance(observed,datetime) and observed.utcoffset() is not None
                and now-self.max_age <= observed <= now+timedelta(minutes=2)):
            return on_hand-reserved
        return None

    def rows(self, reader, origin, part, now):
        active(reader, "plants", origin)
        active(reader, "parts", part)
        warehouses = [(key, row) for key,row in reader.query("warehouses", active=True)
                      if row["plant_id"] == origin or (origin,row["plant_id"]) in DEMO_ROUTES]
        stock = {key:row for key,row in reader.query("inventory", part_id=part)}
        plants = {key for key, _ in reader.query("plants", active=True)}
        output = {}
        for key, warehouse in warehouses:
            plant = warehouse["plant_id"]
            if plant not in plants:
                continue
            row = stock.get(f"{key}~{part}", {})
            observed = row.get("observed_at")
            quantity = self.available(row,now) if row.get("warehouse_id") == key and row.get("plant_id") == plant else None
            item = {"plant_id":plant, "warehouse_id":key, "part_id":part,
                    "availability":"known" if quantity is not None else "unknown"}
            if isinstance(observed,datetime) and observed.utcoffset() is not None:
                item["as_of"] = observed
            if row.get("source"):
                item["source"] = row["source"]
            if row.get("data_origin"):
                item["data_origin"] = row["data_origin"]
            if quantity is not None:
                item["available_qty"] = quantity
            output[key] = item
        return output

    def decide(self, reader, origin, warehouse, part, quantity, equipment, now, *, synthetic_only=False):
        site = active(reader, "warehouses", warehouse)
        if site["plant_id"] != origin:
            raise missing()
        equipment_row = asset(reader,equipment,origin) if equipment else None
        if equipment:
            active(reader,"equipment_parts",f"{equipment}~{part}")
        summary, snapshot = self.coverage(reader,origin,warehouse,part,quantity,now,synthetic_only=synthetic_only)
        if equipment_row and equipment_row["criticality"] == "critical":
            summary.update(recommendation="escalate")
            return summary, snapshot
        if summary["recommendation"] != "procurement" or not equipment:
            return summary, snapshot
        candidates = reader.query("compatible_parts",equipment_id=equipment,primary_part_id=part,status="approved")
        options = []
        for _, candidate in candidates:
            alternate = candidate["alternative_part_id"]
            alternate_part = reader.get("parts", alternate)
            mapping = reader.get("equipment_parts", f"{equipment}~{alternate}")
            if not alternate_part or not alternate_part.get("active") or not mapping or not mapping.get("active"):
                continue
            if synthetic_only and any(row.get('data_origin') != 'synthetic' for row in (candidate, alternate_part, mapping)):
                raise Problem(403,'EXTERNAL_SCOPE_DENIED','The external agent accepts synthetic demo records only.')
            decision, alternative_stock = self.coverage(reader,origin,warehouse,alternate,quantity,now,synthetic_only=synthetic_only)
            if decision["recommendation"] == "unknown":
                options.append((2, alternate, decision, alternative_stock))
            elif decision["recommendation"] in {"stock_reservation","stock_transfer"}:
                options.append((int(decision["recommendation"] == "stock_transfer"),alternate,decision,alternative_stock))
        if options:
            rank, alternate, decision, replacement = min(options,key=lambda option: option[:2])
            if rank == 2:
                summary.update(recommendation="unknown")
            else:
                summary.update(recommendation="alternative",alternative_part_id=alternate,
                    alternative_recommendation=decision["recommendation"],approval_required=True,
                    lines=decision["lines"],local_coverage=decision["local_coverage"],remote_coverage=decision["remote_coverage"])
                snapshot = {"primary":snapshot, "alternative":replacement}
        return summary, snapshot

    def coverage(self, reader, origin, warehouse, part, quantity, now, *, synthetic_only=False):
        all_rows = self.rows(reader,origin,part,now)
        if warehouse not in all_rows:
            raise missing()
        rows = {key: row for key,row in all_rows.items() if row["plant_id"] != origin or key == warehouse}
        if synthetic_only and any(row.get('data_origin') != 'synthetic' and
                                  ('as_of' in row or 'available_qty' in row) for row in rows.values()):
            raise Problem(403,'EXTERNAL_SCOPE_DENIED','The external agent accepts synthetic demo records only.')
        snapshot = {key:row.get("available_qty") for key,row in sorted(rows.items())}
        local = snapshot[warehouse]
        result = {"recommendation":"unknown", "warehouse_id":warehouse, "part_id":part,
                  "demand_quantity":quantity, "lines":[], "approval_required":False}
        if local is not None and local >= quantity:
            result.update(recommendation="stock_reservation",local_coverage=quantity,remote_coverage=0,shortfall=0)
            return result, {warehouse:local}
        if any(value is None for value in snapshot.values()):
            return result, snapshot
        left = quantity-local
        ordered = sorted(((key,value) for key,value in snapshot.items() if key != warehouse and value > 0),
                         key=lambda pair:(-pair[1],pair[0]))
        lines = []
        for key, value in ordered:
            amount = min(value,left)
            lines.append({"source_warehouse_id":key,"quantity":amount})
            left -= amount
            if left == 0:
                break
        result.update(recommendation="procurement" if left else "stock_transfer",local_coverage=local,
                      remote_coverage=quantity-local-left,shortfall=left,lines=lines,approval_required=True)
        return result, snapshot
