
import pandas as pd
import pickle

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report

# 1. Load dataset
data = pd.read_csv("dataset.csv")

print("Dataset loaded successfully!")
print(data.head())

# 2. Separate input and output
X = data[["temperature", "humidity", "co2"]]
y = data["risk"]

# 3. Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)

# 4. Create machine learning model
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42
)

# 5. Train model
model.fit(X_train, y_train)

print("\nModel training completed!")

# 6. Predict
y_pred = model.predict(X_test)

# 7. Evaluate model
print("\nModel Accuracy:",
      accuracy_score(y_test, y_pred))

print("\nClassification Report:")
print(classification_report(y_test, y_pred, zero_division=0))

# 8. Save model
with open("model.pkl", "wb") as file:
    pickle.dump(model, file)

print("\nModel saved successfully!")
