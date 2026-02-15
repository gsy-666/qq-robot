from fastapi import FastAPI, Request, HTTPException
import requests
import os
import hmac
import hashlib
import json

app = FastAPI()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
QQ_APP_SECRET = os.getenv("QQ_APP_SECRET")

if not DEEPSEEK_API_KEY:
    raise ValueError("请配置 DEEPSEEK_API_KEY 环境变量")

def get_deepseek_answer(question: str) -> str:
    url = "https://api.deepseek.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": question}],
        "temperature": 0.7
    }
    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"AI 回答出错：{str(e)}"

def verify_qq_signature(body: bytes, signature: str) -> bool:
    if not QQ_APP_SECRET:
        return True
    computed_signature = hmac.new(
        QQ_APP_SECRET.encode(), body, hashlib.sha1
    ).hexdigest()
    return hmac.compare_digest(computed_signature, signature)

@app.post("/callback")
async def qq_callback(request: Request):
    body = await request.body()
    signature = request.headers.get("X-Signature", "")
    
    if not verify_qq_signature(body, signature):
        raise HTTPException(status_code=403, detail="签名验证失败")
    
    try:
        data = json.loads(body)
        if data.get("type") == "message" and data.get("content"):
            question = data["content"]
            answer = get_deepseek_answer(question)
            return {
                "reply": answer,
                "at_sender": True,
                "success": True
            }
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.get("/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 10000)),
        log_level="info"
    )