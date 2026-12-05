"""Print a summary of the validated synthetic dataset."""
from dataset_common import parser, run
from validate_dataset import validate


def main():
    root = parser(__doc__).parse_args().output
    report = validate(root)
    print("Bhasha Manufacturing Pvt. Ltd. — synthetic demonstration data")
    for name, count in report["counts"].items():
        print(f"{name:<22} {count:>4}")
    print(f"Total records          {sum(report['counts'].values()):>4}")
    print(f"Searchable PDFs        {report['knowledge']['pdf']:>4}")
    print(f"Scenario preconditions {report['verified_scenario_preconditions']:>4}")
    print("Future business behavior: NOT VERIFIED")


if __name__ == "__main__":
    run(main)
