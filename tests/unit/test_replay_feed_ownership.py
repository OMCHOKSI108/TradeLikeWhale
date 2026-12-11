"""Canonical ownership checks for historical replay helpers."""


def test_replay_feed_is_owned_by_backend_data_feeds():
    from backend.data_feeds.replay import ReplayFeed, load_candles

    assert ReplayFeed.__module__ == "backend.data_feeds.replay"
    assert load_candles.__module__ == "backend.data_feeds.replay"
