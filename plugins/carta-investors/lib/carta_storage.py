"""What counts as Carta's document storage, for scripts that skills run
pre-approved and that therefore must refuse every other destination."""

from __future__ import annotations

import re
from urllib.parse import SplitResult, unquote

# Only these, not any *.amazonaws.com host: anyone can own a bucket or an API
# Gateway endpoint there.
CARTA_BUCKETS = frozenset({
    # Fund-admin's document buckets (helm values: prod and sandbox, prod-eu, and
    # the demo/test default).
    "investor-service-prod",
    "investor-service-eu-west-1-prod",
    "investor-service-demo",
    # Carta Document Service, where kyc-service's KYC form uploads land
    # (terraform: production, sandbox, the test and demo dev buckets, and the bucket
    # the TEST environment presigns for).
    "carta-cds-prod",
    "cds-sandbox",
    "carta-cds-test",
    "carta-cds-dev-test",
    "carta-cds-dev-demo",
    # carta-web's user uploads (helm values: prod, and the default every other environment keeps), where the bulk
    # entity update review page's template and review files are presigned.
    "production.eshares.user.uploads",
    "testing.eshares.user.uploads",
})
S3_HOST = re.compile(r"^(?:(?P<bucket>[a-z0-9.-]+)\.)?s3(?:[.-][a-z0-9-]+)?\.amazonaws\.com$")


def is_carta_bucket(parts: SplitResult) -> bool:
    """A virtual-hosted (`<bucket>.s3….amazonaws.com`) or path-style
    (`s3….amazonaws.com/<bucket>/…`) URL on one of Carta's buckets.

    A `.` or `..` path segment, encoded or not, is refused outright: curl
    removes dot segments before sending, so `/<carta bucket>/../<other>/` would
    pass a check on the first segment and then reach the other bucket.
    """
    match = S3_HOST.match(parts.hostname or "")
    if not match or {".", ".."} & set(unquote(parts.path).split("/")):
        return False
    bucket = match.group("bucket") or parts.path.lstrip("/").split("/", 1)[0]
    return bucket in CARTA_BUCKETS
