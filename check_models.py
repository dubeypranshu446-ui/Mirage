import os
from dotenv import load_dotenv
from groq import Groq

# Load your environment variables
load_dotenv(override=True)

# Authenticate with your exact key
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Fetch and print only the models you are permitted to use
print("\n--- YOUR APPROVED MODELS ---")
for model in client.models.list().data:
    print(model.id)
print("----------------------------\n")