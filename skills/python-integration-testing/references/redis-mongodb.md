# Redis and MongoDB

## Redis

```python
def test_cached_price_is_returned(redis: Redis) -> None:
    """BR-04: a stored price is read back as an integer."""
    cache = PriceCache(redis)

    cache.put("mug", 500)

    assert cache.get("mug") == 500
    assert cache.get("other") is None


def test_price_expires(redis: Redis) -> None:
    """BR-05: a price is kept for 60 seconds at most."""
    cache = PriceCache(redis, ttl_seconds=60)

    cache.put("mug", 500)

    assert 0 < redis.ttl("price:mug") <= 60  # No waiting for the expiry
```

- Check expiry with `ttl`, not by waiting.
- Locks: two clients try to take the same one; only one succeeds, and it has an expiry.
- Values are `bytes` unless the client uses `decode_responses`: use the same option as production.
- Also test the behavior when Redis is down, if the cache is optional: a client that points to a closed port.

## MongoDB

```python
@pytest.fixture
def reviews(mongo: Database[dict[str, Any]]) -> ReviewStore:
    """Store with the indexes that production creates."""
    store = ReviewStore(mongo)
    store.create_indexes()
    return store


def test_average_uses_only_the_product(reviews: ReviewStore) -> None:
    """BR-06: the average ignores other products."""
    reviews.add("mug", "ana", 5)
    reviews.add("mug", "luis", 4)
    reviews.add("pen", "ana", 1)

    average = reviews.average("mug")

    assert average == 4.5


def test_author_reviews_once(reviews: ReviewStore) -> None:
    """BR-07: the unique index rejects a second review."""
    reviews.add("mug", "ana", 5)

    with pytest.raises(DuplicateKeyError):
        reviews.add("mug", "ana", 1)
```

- Create the indexes with the project's own code: without them, uniqueness tests prove nothing.
- Multi-document transactions need a replica set; a plain container does not have one. Start it with `--replSet` and initiate it, or use `MongoDBAtlasLocalContainer`.
- Old documents without the new fields are part of the contract: insert one and read it.
