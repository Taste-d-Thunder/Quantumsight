"""Quantum circuit definition and device helpers."""
import torch
import pennylane as qml


def get_quantum_device(num_qubits: int = 4):
    """Return a PennyLane simulator device."""
    try:
        dev = qml.device("default.qubit", wires=num_qubits)
        return dev
    except Exception as e:
        print(f"Could not initialize quantum device: {e}")
        raise


def quantum_circuit(inputs, weights):
    """Quantum circuit with amplitude encoding."""
    num_qubits = weights.shape[-1] if hasattr(weights, 'shape') else 4
    inputs = torch.abs(inputs)
    inputs = inputs / torch.norm(inputs, dim=-1, keepdim=True)

    qml.AmplitudeEmbedding(
        inputs,
        wires=range(num_qubits),
        normalize=True,
        pad_with=0.0
    )
    qml.BasicEntanglerLayers(weights, wires=range(num_qubits))

    return [qml.expval(qml.PauliZ(i)) for i in range(num_qubits)]
