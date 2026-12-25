"""Two scanners that see one secret report it once."""

from collections import Counter

from shared.findings import FindingData, ProofStatus


def _place(finding: FindingData) -> tuple[str, int, str | None]:
    return finding.path, finding.line, finding.commit


def _same_kind(finding: FindingData, check: FindingData) -> bool:
    """Whether the checker's detector, say "Github", is what the rule "github-pat" looks for."""
    detector = check.rule_id.split(":")[-1].lower()
    return detector in finding.rule_id.replace("-", "").lower()


def merge(
    found: list[FindingData], checker: list[FindingData]
) -> tuple[list[FindingData], list[FindingData]]:
    """Folds the checker's result into the other scanner's finding at the same place.

    A place with several findings, or two kinds of secret, is left alone: we
    could not tell which was checked.
    """
    count = Counter(map(_place, found))
    checks: dict[tuple[str, int, str | None], list[FindingData]] = {}
    for item in checker:
        checks.setdefault(_place(item), []).append(item)
    folded: set[tuple[str, int, str | None]] = set()
    merged = []
    for finding in found:
        place = _place(finding)
        here = checks.get(place, [])
        if count[place] != 1 or len(here) != 1 or not _same_kind(finding, here[0]):
            merged.append(finding)
            continue
        [check] = here
        folded.add(place)
        update = {
            "proof_status": check.proof_status,
            "proof_reason": check.proof_reason,
            "checked": check.checked or check.proof_status is ProofStatus.CONFIRMED,
        }
        merged.append(finding.model_copy(update=update))
    return merged, [item for item in checker if _place(item) not in folded]
