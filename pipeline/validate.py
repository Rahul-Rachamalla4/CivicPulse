"""Row checks. A failing row is set aside with a reason code - never dropped, never silently fixed.
Skeleton: real rules come from the client's BRD (Week 2)."""

REASON_CODES = {
    "STRUCT_MISSING": "required field is empty",
    "VALUE_INVALID": "value not in allowed list / wrong type",
    "SENSE_DATES": "closed date is before opened date",
    # TODO: add codes from the client's BRD
}


def validate() -> int:
    print("validate stub: rules will be added in Week 2")
    return 0


if __name__ == "__main__":
    raise SystemExit(validate())
