"""The pilot's agreements: where something may be sent outside their machine (spec sections 1 and 4).

The pilot agrees per destination, and may revoke an agreement at any time. Agreements live in the life folder,
one destination per line; blank lines and lines starting with "#" are ignored. The frame reads the file before
every send, so a line the pilot removes stops the very next send. Nothing in Carlin writes this file.
"""

from carlin.life_folder import LifeFolder


class Agreements:
    def __init__(self, folder: LifeFolder) -> None:
        self.path = folder.agreements

    def allow(self, destination: str | None) -> bool:
        """Whether something may go to ``destination``; ``None`` is the pilot's own machine."""
        if destination is None:
            return True
        if not self.path.exists():
            return False
        lines = (line.strip() for line in self.path.read_text(encoding="utf-8").splitlines())
        return destination in {line for line in lines if line and not line.startswith("#")}
