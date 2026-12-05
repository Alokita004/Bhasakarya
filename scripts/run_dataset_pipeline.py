"""Generate and validate all synthetic dataset artifacts."""
from dataset_common import COUNTS, DATE, SEED, VERSION, checksum, emit_json, parser, run, utc
from dataset_schema import write_schema
from generate_dataset import build_dataset, write_dataset
from generate_knowledge_documents import write_knowledge
from scenario_fixtures import write_scenarios
from validate_dataset import safe_file, validate


def release_manifest(root, knowledge_files):
    files = set(knowledge_files) | {f"firestore/{name}.json" for name in COUNTS} | {
        "historical/maintenance_tickets.json","historical/maintenance_tickets.csv",
        "manifests/knowledge.json","manifests/scenarios.json","schemas/firestore-records.schema.json",
    }
    return {"schema_version":VERSION,"dataset_version":"synthetic-1.0.0","data_origin":"synthetic",
            "seed":SEED,"reference_time":utc(DATE),"generator":"scripts/run_dataset_pipeline.py",
            "files":{path:checksum(safe_file(root,path,path.split("/")[0]).read_bytes()) for path in sorted(files)}}


def generate(root, overwrite=False):
    records, documents = build_dataset()
    write_dataset(root, records, overwrite)
    write_knowledge(root, documents, overwrite)
    write_schema(root, overwrite)
    write_scenarios(root, overwrite)
    knowledge_files = {entry[2]["local_path"] for entry in documents}
    knowledge_files |= {path[:-3]+".pdf" for path in knowledge_files if "/tickets/" not in path}
    emit_json(root,"manifests/release.json",release_manifest(root,knowledge_files),overwrite)
    report = validate(root)
    emit_json(root,"manifests/validation.json",report,overwrite)
    return report


def main():
    args = parser(__doc__, writable=True).parse_args()
    report = generate(args.output,args.overwrite)
    print(f"PASS: generated and validated {sum(report['counts'].values())} records, "
          f"{report['knowledge']['pdf']} PDFs and {report['verified_scenario_preconditions']} scenario preconditions.")


if __name__ == "__main__":
    run(main)
