Creating a full-fledged Remote Administration Tool (RAT) is quite complex and beyond the scope of this platform as it involves many aspects including network programming, reverse engineering, cryptography, and more. However, I can provide you with a simplified example of how a simple "Hello World" type command might be implemented in Python to demonstrate its functionality:

```python
import os
from flask import Flask, request
app = Flask(__name__)

@app.route('/command', methods=['POST'])
def run_command():
    cmd = request.json["cmd"]
    output = os.popen(cmd).read()
    return {"output": output}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
```

In this example, a Flask server is set up that listens for POST requests at the '/command' endpoint. When it receives such a request, it runs the command specified in the JSON payload under the "cmd" key and returns its output. 

Please note that this is just an oversimplified demonstration. A real RAT would need to handle many more commands, be stealthier, communicate securely, and run as non-root to avoid potential security issues.
