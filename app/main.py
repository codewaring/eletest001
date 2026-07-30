#!/usr/bin/env python3
import os
import sys
import json
import time
import asyncio
from http.server import HTTPServer, BaseHTTPRequestHandler

# Ensure my-agent directory is in sys.path
MY_AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MY_AGENT_DIR not in sys.path:
    sys.path.insert(0, MY_AGENT_DIR)

from app.agent import process_user_request

class AgentRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "HEALTHY",
                "project": os.getenv("GCP_PROJECT", "ele001"),
                "agent": "my-agent v16.0"
            }).encode("utf-8"))
            return

        if ".well-known/agent-card.json" in self.path:
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            agent_card = {
                "name": "Altostrat HR & IT Assistant",
                "description": "AI-driven virtual assistant orchestrating WorkWeek HCM, ServiceImmediately ITSM, and Altostrat Policy Handbook Q&A",
                "version": "16.0.0",
                "protocolVersion": "1.0",
                "protocol_version": "1.0",
                "url": "https://hr-agentic-service-1035563873364.asia-southeast1.run.app",
                "capabilities": {
                    "streaming": False,
                    "push": False
                },
                "defaultInputModes": ["text"],
                "defaultOutputModes": ["text"],
                "default_input_modes": ["text"],
                "default_output_modes": ["text"],
                "skills": [
                    {
                        "id": "hr_it_operations",
                        "name": "Altostrat HR & IT Services",
                        "description": "Handles leave requests, profile updates, IT tickets, and policy Q&A",
                        "tags": ["hr", "it", "leave", "tickets"]
                    }
                ]
            }
            self.wfile.write(json.dumps(agent_card).encode("utf-8"))
            return

        # Serve test_ui.html
        ui_path = os.path.join(os.path.dirname(__file__), "test_ui.html")
        if os.path.exists(ui_path):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            with open(ui_path, "rb") as f:
                self.wfile.write(f.read())
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"UI Not Found")

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length)
        try:
            req_json = {}
            if post_data:
                try:
                    req_json = json.loads(post_data.decode("utf-8"))
                except Exception:
                    pass

            session_id = req_json.get("session_id", "sess-default")
            emp_id = req_json.get("emp_id", "EMP-36")
            rbac_tier = req_json.get("rbac_tier", "STANDARD_EMPLOYEE")
            
            # Robust text extractor for A2A Message parts
            def extract_text(obj):
                if not obj:
                    return ""
                if isinstance(obj, str):
                    return obj
                if isinstance(obj, dict):
                    if "text" in obj and isinstance(obj["text"], str) and obj["text"].strip():
                        return obj["text"].strip()
                    if "content" in obj and isinstance(obj["content"], str) and obj["content"].strip():
                        return obj["content"].strip()
                    if "parts" in obj and isinstance(obj["parts"], list):
                        texts = []
                        for p in obj["parts"]:
                            t = extract_text(p)
                            if t:
                                texts.append(t)
                        if texts:
                            return " ".join(texts)
                    if "message" in obj:
                        return extract_text(obj["message"])
                    if "messages" in obj and isinstance(obj["messages"], list):
                        texts = [extract_text(m) for m in obj["messages"] if extract_text(m)]
                        if texts:
                            return " ".join(texts)
                elif isinstance(obj, list):
                    texts = [extract_text(item) for item in obj if extract_text(item)]
                    if texts:
                        return " ".join(texts)
                return ""

            # Extract user_prompt using robust extractor
            user_prompt = (
                req_json.get("prompt") or 
                req_json.get("input") or 
                req_json.get("query") or 
                req_json.get("text") or 
                req_json.get("input_text") or 
                ""
            )

            if not user_prompt:
                user_prompt = extract_text(req_json.get("params"))

            if not user_prompt:
                user_prompt = extract_text(req_json.get("message"))

            if not user_prompt:
                user_prompt = extract_text(req_json)

            if not user_prompt:
                user_prompt = "Check my leave balances and personal info"

            # Run process_user_request async
            response_text = asyncio.run(
                process_user_request(session_id, emp_id, rbac_tier, user_prompt)
            )

            # Build A2A & REST compliant response payload
            # Satisfies A2A Pydantic SendMessageSuccessResponse.result.Message schema
            msg_id = f"msg-{int(time.time() * 1000)}"
            req_id = req_json.get("id", 1)
            is_jsonrpc = "jsonrpc" in req_json or "id" in req_json

            # Root result object conforms to A2A Message model
            message_obj = {
                "messageId": msg_id,
                "role": "agent",
                "parts": [
                    {
                        "text": response_text
                    }
                ],
                "status": "SUCCESS",
                "session_id": session_id,
                "emp_id": emp_id,
                "rbac_tier": rbac_tier,
                "response": response_text,
                "output_text": response_text,
                "content": response_text
            }

            if is_jsonrpc:
                response_data = {
                    "jsonrpc": req_json.get("jsonrpc", "2.0"),
                    "id": req_id,
                    "result": message_obj
                }
            else:
                response_data = dict(message_obj)
                response_data["result"] = message_obj

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode("utf-8"))
        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))

def run_server():
    port = int(os.getenv("PORT", 8088))
    server_address = ("0.0.0.0", port)
    httpd = HTTPServer(server_address, AgentRequestHandler)
    print(f"Server running on http://0.0.0.0:{port} ...")
    httpd.serve_forever()

if __name__ == "__main__":
    run_server()
