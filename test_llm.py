import os
from llama_cpp import Llama

model_path = os.environ.get("MODEL_PATH")
print(f"Model path from environment: {model_path}")
try:
    llm = Llama(model_path=model_path)
    print("Model loaded successfully!")
except Exception as e:
    print(f"Failed to load model: {e}")
