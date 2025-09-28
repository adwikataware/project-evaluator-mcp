import subprocess
import time

# Start MCP server
print("🚀 Starting Code Evaluation MCP server...")
subprocess.Popen(["python", "code_mcp_server.py"])

# Wait a bit so the server boots up
time.sleep(3)

# Start Streamlit frontend
print("🎨 Starting Code Evaluation frontend UI...")
subprocess.run(["streamlit", "run", "code_streamlit_app.py", "--server.port", "8503"])
