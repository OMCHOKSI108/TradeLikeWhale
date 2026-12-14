"""Canonical ownership checks for the worker activation gate."""

from pathlib import Path


def test_activation_gate_is_owned_by_backend_core():
    from backend.core.execution.activation import ActivationGate

    assert ActivationGate.__module__ == "backend.core.execution.activation"
    assert not Path("core/execution/activation.py").exists()
