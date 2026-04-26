from etlkit import ValidationResult


class FakeFetcher:
    def __init__(self, *batches):
        self.batches = batches
        self.called = False

    def fetch(self):
        self.called = True
        yield from self.batches


class FakeTransformer:
    def __init__(self):
        self.called = False

    def transform(self, data: int) -> int:
        self.called = True
        return data * 2


class FakeValidator:
    def __init__(self, invalid=None):
        self.called = False
        self.invalid = invalid

    def validate(self, data: int):
        self.called = True
        return ValidationResult(valid=data + 1, invalid=self.invalid)


class FakeRepository:
    def __init__(self):
        self.called = False
        self.saved_value = None

    def save(self, data: int) -> None:
        self.called = True
        self.saved_value = data


class FakeQuarantine:
    def __init__(self):
        self.called = False
        self.data = None

    def save(self, data: list[str]) -> None:
        self.called = True
        self.data = data
