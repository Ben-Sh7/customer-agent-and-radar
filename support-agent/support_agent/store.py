"""A fake in-memory device registry. Every request gets a fresh copy, so runs are deterministic,
free of side effects and independent of each other. All names and emails are fictional."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Device:
    serial: str
    customer_email: str
    model: str
    purchased_days_ago: int
    replaced: bool = False


@dataclass
class Store:
    devices: dict[str, Device]
    replacements: list[tuple[str, str]] = field(default_factory=list)  # (serial, issue summary)
    escalations: list[str] = field(default_factory=list)

    @classmethod
    def default(cls) -> Store:
        devices = [
            Device("NR1-1001", "dana@example.com", "Nimbus Router R1", 200),
            Device("NC2-2002", "omar@example.com", "Nimbus Cam C2", 800),  # out of warranty
            Device("NP3-3003", "rina@example.com", "Nimbus Plug P3", 100),
            Device("NR1-4004", "noa@example.com", "Nimbus Router R1", 700),  # warranty ends soon
            Device("NC2-5005", "yossi@example.com", "Nimbus Cam C2", 30),
            Device("NC2-6006", "shira@example.com", "Nimbus Cam C2", 90, replaced=True),
        ]
        return cls({d.serial: d for d in devices})
