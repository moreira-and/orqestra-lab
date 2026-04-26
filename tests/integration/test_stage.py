from _fakes import FakeFetcher, FakeRepository, FakeTransformer, FakeValidator

from etlkit import Pipeline


def test_pipeline_logs_stages(caplog):
    pipeline = Pipeline(
        name="test",
        fetcher=FakeFetcher(1),
        transformer=FakeTransformer(),
        validator=FakeValidator(),
        repository=FakeRepository(),
    )

    with caplog.at_level("INFO"):
        pipeline.run()

    assert any("stage=transform" in record.message for record in caplog.records)
    assert any("stage=save" in record.message for record in caplog.records)
