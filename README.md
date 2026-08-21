# Rooila Bot Example (Python)

This repository contains an open-source example of how to build and integrate a chat bot for the **Rooila** platform using Python.

## Features

- 🔑 **API Key Authentication:** Log in securely using your Rooila Bot API Key.
- 📡 **Real-time Listening:** Connects to the Rooila Server-Sent Events (SSE) stream to instantly receive messages.
- 🤖 **Auto-Reply Engine:** Automatically detects incoming messages from groups or friends and replies directly to the source.
- 👥 **Group Joins:** Allows the bot to join new groups using standard invite codes.
- ⚡ **Asynchronous Background Tasks:** Keeps the bot "online" by pinging the server in the background and gracefully handles abrupt exits (like CTRL+C).

## Prerequisites

- Python 3.7 or higher installed on your system.
- A valid **API Key** for your Rooila account.

## Installation

1. Clone or download this repository to your local machine.
2. Navigate to the `bot` directory:
   ```bash
   cd bot
   ```
3. (Optional but recommended) Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```
4. Install the required dependencies using pip:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Start the bot by running the script:
   ```bash
   python bot.py
   ```
2. You will be prompted to enter your **Rooila API Key**. Paste it and press Enter.
3. Once successfully logged in, you will see the Main Menu:
   - **Option 1:** Enter a Group Invite Code to send a join request.
   - **Option 2:** Start listening to real-time events and automatically reply to incoming messages.
   - **Option 3:** Exit the application cleanly.


## Security Warning ⚠️

- **Never hardcode** your real API Key into the script if you plan to share your code publicly. 
- **Do not commit** your API Key to GitHub or any public repository.
- Treat your API Key like a password; anyone who has it can log into your account and perform actions on your behalf.

## Contributing

This is a foundation meant to be expanded. Feel free to modify the `send_message` or `start_listening` logic to implement custom commands (e.g., `!help`, `!ping`), moderation tools, or integrate third-party AI APIs like OpenAI to make the bot smarter!

## License

This project is licensed under the [MIT License](LICENSE) - see the LICENSE file for details.
