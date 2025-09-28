import subprocess
import time

# Start MCP server
print("🚀 Starting Innovation & Novelty MCP server...")
subprocess.Popen(["python", "mcp_server.py"])

# Wait a bit so the server boots up
time.sleep(3)

# Start Streamlit frontend
print("🎨 Starting Innovation & Novelty frontend UI...")
subprocess.run(["streamlit", "run", "innovation_streamlit_app.py", "--server.port", "8502"])
