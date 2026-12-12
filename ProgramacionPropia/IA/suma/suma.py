import numpy as np

np.random.seed(42)

# Red: 2 entradas -> 4 neuronas ocultas -> 1 salida
W1 = np.random.randn(2, 4) * 0.1
b1 = np.zeros((1, 4))
W2 = np.random.randn(4, 1) * 0.1
b2 = np.zeros((1, 1))

def relu(x):
    return np.maximum(0, x)

def relu_deriv(x):
    return (x > 0).astype(float)

def forward(X):
    z1 = X @ W1 + b1
    a1 = relu(z1)
    z2 = a1 @ W2 + b2
    return z2, a1, z1

def train(X, y, lr=0.001, epochs=5000):
    global W1, b1, W2, b2

    for epoch in range(epochs):
        # Forward
        pred, a1, z1 = forward(X)

        # Loss (MSE)
        loss = np.mean((pred - y) ** 2)

        # Backward
        d_pred = 2 * (pred - y) / len(y)

        dW2 = a1.T @ d_pred
        db2 = d_pred.sum(axis=0, keepdims=True)

        d_a1 = d_pred @ W2.T
        d_z1 = d_a1 * relu_deriv(z1)
·
        dW1 = X.T @ d_z1
        db1 = d_z1.sum(axis=0, keepdims=True)

        # Actualizar pesos
        W1 -= lr * dW1
        b1 -= lr * db1
        W2 -= lr * dW2
        b2 -= lr * db2

        if epoch % 500 == 0:
            print(f"Epoch {epoch:4d} | Loss: {loss:.6f}")


# Datos de entrenamiento: pares (a, b) -> a + b
# Normalizamos diviendo entre 10 para que la red trabaje con valores pequeños
X_train = np.array([[1, 2], [3, 4], [5, 6], [2, 7], [0, 5],
                    [8, 1], [3, 3], [4, 6], [9, 0], [1, 9]]) / 10.0
y_train = np.array([[3], [7], [11], [9], [5],
                    [9], [6], [10], [9], [10]]) / 10.0

print("=== Entrenando la red neuronal ===\n")
train(X_train, y_train, lr=0.01, epochs=5000)

print("\n=== Pruebas ===")
pruebas = [(1, 2), (3, 4), (5, 5), (7, 3), (0, 8)]
for a, b in pruebas:
    entrada = np.array([[a, b]]) / 10.0
    pred, _, _ = forward(entrada)
    resultado = pred[0, 0] * 10
    print(f"  {a} + {b} = {resultado:.4f}  (esperado: {a + b})")
