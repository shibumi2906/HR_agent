import os

# Import-time settings need a key; all provider clients in tests are mocked.
os.environ["OPENAI_API_KEY"] = "test-key-never-sent"
