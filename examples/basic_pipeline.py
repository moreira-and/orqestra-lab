from etlkit import Pipeline
from etlkit.testing import AcceptAllValidator, CollectingRepository, InMemoryFetcher
from etlkit.transforms import NoTransformation


def main() -> None:
    repository = CollectingRepository[int]()

    summary = Pipeline(
        name="basic-example",
        fetcher=InMemoryFetcher([1, 2, 3]),
        transformer=NoTransformation(),
        validator=AcceptAllValidator(),
        repository=repository,
    ).run()

    print(f"saved={repository.items}")
    print(f"summary={summary}")


if __name__ == "__main__":
    main()
