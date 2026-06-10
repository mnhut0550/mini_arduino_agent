import enum

class BuildStatus(str, enum.Enum):
    pending = "pending"
    success = "success"
    failed = "failed"

class ArtifactType(str, enum.Enum):
    hex = "hex"
    bin = "bin"
    elf = "elf"
    map = "map"
    log = "log"
    lst = "lst"
    o = "o"