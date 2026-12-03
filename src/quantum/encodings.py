"""Quantum circuits for amplitude and angle encoding."""
import numpy as np
import torch
import pennylane as qml


def amplitude_circuit(inputs, weights):
    """Amplitude embedding variational circuit.

    Args:
        inputs: Input vector or batch of vectors (dimension 2**num_qubits).
        weights: Trainable gate parameters of shape (num_layers, num_qubits).
    """
    num_qubits = weights.shape[-1]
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


def angle_circuit(inputs, weights):
    """Angle embedding variational circuit.

    Args:
        inputs: Input vector or batch of vectors (dimension num_qubits).
        weights: Trainable gate parameters of shape (num_layers, num_qubits).
    """
    num_qubits = weights.shape[-1]
    max_val = torch.max(torch.abs(inputs), dim=-1, keepdim=True)[0]
    inputs = (inputs / (max_val + 1e-8)) * np.pi

    qml.AngleEmbedding(inputs, wires=range(num_qubits), rotation='Y')
    qml.BasicEntanglerLayers(weights, wires=range(num_qubits))

    return [qml.expval(qml.PauliZ(i)) for i in range(num_qubits)]


CIRCUITS = {
    'amplitude': amplitude_circuit,
    'angle': angle_circuit,
}
