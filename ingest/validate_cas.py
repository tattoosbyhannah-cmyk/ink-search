"""Check every CAS number, fill the substance table and write the review files. No network use.

Run:  venv/bin/python -m ingest.validate_cas
"""
from . import common


def main():
    subs, failures, mismatches = common.load_substances()
    con = common.connect()
    with con:
        common.save_substances(con, subs)
        common.save_corrections(con, common.load_corrections())
    common.write_review("cas_failures.csv", failures,
                        ["table", "name", "value", "reason", "count", "examples"])
    common.write_review("cas_mismatches.csv", mismatches,
                        ["name", "sheet_cas", "our_cas", "also_listed_as", "count", "examples"])
    print(f"{len(subs)} valid substances, {len(failures)} failed entries, {len(mismatches)} mismatches")


if __name__ == "__main__":
    main()
