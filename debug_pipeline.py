import os
import asyncio
import traceback
import sqlitecloud
from dotenv import load_dotenv

# Import the isolated service
from services.ai_translation_service import SQLTranslatorService

async def main():
    print("--- 1. Initialize Environment ---")
    load_dotenv()
    
    db_conn_str = os.getenv("DB_CONNECTION_STRING")
    api_key = os.getenv("GOOGLE_API_KEY")
    
    if not db_conn_str:
        print("WARNING: DB_CONNECTION_STRING is missing or None in .env!")
    if not api_key:
        print("WARNING: GOOGLE_API_KEY is missing or None in .env!")
        
    if db_conn_str and api_key:
        print("Environment loaded successfully.")
        
    print("\n--- 2. Instantiate Core AI Service ---")
    ai_service = SQLTranslatorService(
        model_name="gemini-2.5-flash",
        api_key=api_key
    )
    print("SQLTranslatorService instantiated successfully.")

    print("\n--- 3. Establish Direct DB Connection ---")
    try:
        conn = sqlitecloud.connect(db_conn_str)
        conn.execute("USE DATABASE querysense.db")
        cursor = conn.execute("SELECT COUNT(*) FROM users;")
        count = cursor.fetchone()[0]
        print(f"Connection Successful! Total users in database: {count}")
    except Exception as e:
        print(f"Database connection failed: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

    print("\n--- 4. Execute Translation Without Shielding ---")
    prompt = "Show me users from Canada"
    print(f"Test Prompt: '{prompt}'")
    try:
        sql = await ai_service.translate(prompt)
        print("Translation Successful!")
        print(f"Generated SQL: {sql}")
    except Exception as e:
        print("\n!!! RAW UNMASKED EXCEPTION DETECTED !!!")
        traceback.print_exc()
        print("=========================================\n")

if __name__ == "__main__":
    asyncio.run(main())
