import os
from dotenv import load_dotenv
from google import genai

# 載入專案根目錄 .env 設定
load_dotenv(override=True)

API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("LLM_API_KEY")
MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")  #gemini-4-hydrogen
USE_VERTEXAI = os.environ.get("GEMINI_VERTEXAI", "false").lower() == "true"

if not API_KEY:
    raise ValueError("請確認 .env 已設定 GEMINI_API_KEY")

# 預設走 Gemini Developer API (generativelanguage.googleapis.com)；僅在 GCP 專案已啟用 Vertex AI API 時才設 GEMINI_VERTEXAI=true
client = genai.Client(vertexai=USE_VERTEXAI, api_key=API_KEY)

try:
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents="你好，請用一句話確認你已成功連線。"
    )
    print(f"{MODEL_NAME}）回覆：")
    print(response.text)
except Exception as e:
    print(f"測試失敗：{e}")
