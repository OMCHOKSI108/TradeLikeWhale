from backend.brokers.delta.auth import build_request_signature


def test_delta_signature_matches_canonical_request() -> None:
    assert (
        build_request_signature(
            method="post",
            timestamp="1700000000",
            path="/v2/orders",
            query="?a=1",
            body='{"size":1}',
            api_secret="secret",
        )
        == "206655f442120b5e06cee2f1378ea6c01c2acef57c3504d4c6ab2692700f430c"
    )
