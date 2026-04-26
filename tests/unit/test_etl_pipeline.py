import pytest
from _fakes import (
    FakeFetcher,
    FakeQuarantine,
    FakeRepository,
    FakeTransformer,
    FakeValidator,
)

from etlkit import Pipeline, PipelineError


def test_pipeline_success_flow():
    fetcher = FakeFetcher(10)
    transformer = FakeTransformer()
    validator = FakeValidator()
    repository = FakeRepository()

    summary = Pipeline(
        name="test",
        fetcher=fetcher,
        transformer=transformer,
        validator=validator,
        repository=repository,
    ).run()

    assert fetcher.called
    assert transformer.called
    assert validator.called
    assert repository.called
    assert repository.saved_value == 21
    assert summary.batches_succeeded == 1


def test_pipeline_skips_none_batch():
    fetcher = FakeFetcher(None)
    transformer = FakeTransformer()
    validator = FakeValidator()
    repository = FakeRepository()

    summary = Pipeline(
        name="test",
        fetcher=fetcher,
        transformer=transformer,
        validator=validator,
        repository=repository,
    ).run()

    assert fetcher.called
    assert not transformer.called
    assert not validator.called
    assert not repository.called
    assert summary.batches_skipped == 1


def test_pipeline_calls_quarantine_when_invalid_exists():
    fetcher = FakeFetcher(5)
    transformer = FakeTransformer()
    validator = FakeValidator(invalid=["error1"])
    repository = FakeRepository()
    quarantine = FakeQuarantine()

    Pipeline(
        name="test",
        fetcher=fetcher,
        transformer=transformer,
        validator=validator,
        repository=repository,
        quarantine=quarantine,
    ).run()

    assert quarantine.called
    assert quarantine.data == ["error1"]
    assert repository.called


def test_pipeline_wraps_stage_exception():
    class ExplodingFetcher:
        def fetch(self):
            raise RuntimeError("boom")
            yield

    pipeline = Pipeline(
        name="test",
        fetcher=ExplodingFetcher(),
        transformer=FakeTransformer(),
        validator=FakeValidator(),
        repository=FakeRepository(),
    )

    with pytest.raises(PipelineError) as exc_info:
        pipeline.run()

    assert "stage=fetch" in str(exc_info.value)
