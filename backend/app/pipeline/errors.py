class StageError(Exception):
    """A pipeline stage failed. The message is shown to the user as is."""

    def __init__(self, stage: str, message: str) -> None:
        super().__init__(f"{stage}: {message}")
        self.stage = stage
        self.message = message
