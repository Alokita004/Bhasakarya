"""Authorized lexical retrieval over versioned, checksum-verified source text."""
import hashlib
import re
from pathlib import PurePosixPath

from ..errors import Problem, missing
from .inventory import asset

TOKEN = re.compile(r"[^\W_]+(?:-[^\W_]+)*", re.UNICODE)
STOP = {"a","the","of","in","for","show","mein","me","hai","raha","ka","ki","kya"}
ALIASES = {
    "garmi":"overheating", "garam":"overheating", "tapman":"temperature",
    "purana":"history", "spare":"part", "belt":"conveyor",
}


def terms(text):
    original = {term for term in TOKEN.findall(text.casefold()) if term not in STOP and len(term) > 1}
    return original | {ALIASES[word] for word in original if word in ALIASES}


class Knowledge:
    def __init__(self, root, store):
        self.root = root.resolve()
        self.store = store

    def allowed(self, row, actor, plant=None):
        return (row["status"] == "published" and actor.role in row["allowed_roles"]
                and bool(set(actor.plant_ids) & set(row["plant_ids"]))
                and (plant is None or plant in row["plant_ids"]))

    def contents(self, row):
        relative = PurePosixPath(row["storage_key"])
        if relative.is_absolute() or not relative.parts or relative.parts[0] != "knowledge" or ".." in relative.parts:
            raise missing()
        target = (self.root.joinpath(*relative.parts[1:])).resolve()
        if not target.is_relative_to(self.root) or target.suffix != ".md":
            raise missing()
        try:
            if target.stat().st_size > 256 * 1024:
                raise missing()
            data = target.read_bytes()
            if hashlib.sha256(data).hexdigest() != row["checksum"]:
                raise missing()
            return data.decode("utf-8")
        except (OSError, UnicodeError) as error:
            raise missing() from error

    def open(self, actor, document, revision):
        row = self.store.get("knowledge_documents",f"{document}~{revision}")
        if not row or not self.allowed(row,actor):
            raise missing()
        return self.contents(row)

    def search(self, actor, command):
        actor.require_plant(command.plant_id)
        if command.equipment_id:
            asset(self.store,command.equipment_id,command.plant_id)
        desired = terms(command.query)
        if not desired:
            return []
        results = []
        for key,row in self.store.query("knowledge_documents",status="published"):
            if not self.allowed(row,actor,command.plant_id) or (command.kinds and row["kind"] not in command.kinds):
                continue
            if command.equipment_id and row["equipment_ids"] and command.equipment_id not in row["equipment_ids"]:
                continue
            try:
                text = self.contents(row)
            except Problem as error:
                if error.status == 404:
                    continue
                raise
            sections = {}
            for section in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
                title, _, body = section.partition("\n")
                sections[title.strip()] = " ".join(body.split())
            title_match = 3*len(desired & terms(row["title"]))
            choices = []
            for locator in row["locator_index"]:
                name = locator.get("section")
                passage = sections.get(name,"")
                score = title_match + len(desired & terms(passage))
                if passage and score:
                    choices.append((score, name, passage, locator))
            if choices:
                score, _, passage, locator = min(choices,key=lambda item:(-item[0],item[1]))
                citation = {
                    "document_id":row["document_id"],"revision":row["revision"],"title":row["title"],
                    "kind":row["kind"],"locator":{"section":locator["section"]},
                    "snippet":passage[:480],"data_origin":row["data_origin"],
                    "url":f"/api/v1/knowledge/documents/{row['document_id']}/revisions/{row['revision']}",
                }
                results.append((score,key,citation))
        return [row for _,_,row in sorted(results,key=lambda item:(-item[0],item[1]))[:command.limit]]
