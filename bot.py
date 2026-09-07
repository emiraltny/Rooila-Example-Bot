import os
import sys
import json
import time
import threading
import requests
import sseclient
from PIL import Image
from io import BytesIO

# To enable ANSI colors on Windows
if os.name == 'nt':
    os.system('color')

class Colors:
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    MAGENTA = '\033[95m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

# ==========================================
# Rooila Example Bot Client (Python)
# ==========================================
# This is an open-source example of how to build a bot for Rooila.
# It demonstrates how to log in with an API key, join groups,
# listen to real-time events, and send automated replies.
#
# Requirements:
# pip install -r requirements.txt
# ==========================================

# Base URL for the Rooila server
BASE_URL = "https://rooila.com/api"

class RooilaBot:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.user_data = None
        self.time_offset = 0
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        self.running = True
        self._channel_to_group = {}
        self._recently_kicked = set()
        self.announcements_file = "announcements.json"
        self._announcements = self._load_announcements()

    def _load_announcements(self):
        if os.path.exists(self.announcements_file):
            try:
                with open(self.announcements_file, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_announcements(self):
        try:
            with open(self.announcements_file, "w") as f:
                json.dump(self._announcements, f, indent=4)
        except Exception as e:
            print(f"{Colors.RED}[Bot] Failed to save announcements: {e}{Colors.RESET}")

    def _ping_loop(self):
        """
        Sends a ping every 15 seconds to keep the bot online (updates last_active).
        """
        while self.running:
            try:
                requests.post(f"{BASE_URL}/friends", json={"action": "ping"}, headers=self.headers)
            except Exception:
                pass
            time.sleep(15)

    def login(self) -> bool:
        """
        Logs in to the server using the bot API endpoint.
        Returns True if successful, False otherwise.
        """
        print(f"{Colors.CYAN}[Bot] Logging in...{Colors.RESET}")
        try:
            response = requests.post(f"{BASE_URL}/bot-login", json={"api_key": self.api_key})
            data = response.json()
            if data.get("status") == "success":
                self.user_data = data
                print(f"{Colors.GREEN}[Bot] Successfully logged in as: {self.user_data['username']} (ID: {self.user_data['id']}){Colors.RESET}")
                
                # Sync server time offset
                try:
                    time_res = requests.get(f"{BASE_URL}/time")
                    server_time = time_res.json().get("server_time", int(time.time() * 1000))
                    self.time_offset = server_time - int(time.time() * 1000)
                except Exception:
                    self.time_offset = 0
                
                # Start ping loop to stay online
                threading.Thread(target=self._ping_loop, daemon=True).start()
                
                return True
            else:
                print(f"{Colors.RED}[Bot] Login failed: {data.get('message')}{Colors.RESET}")
                return False
        except Exception as e:
            print(f"{Colors.RED}[Bot] Login error: {e}{Colors.RESET}")
            return False

    def join_group(self, invite_code: str):
        """
        Sends a request to join a group using an invite code.
        Note: The group admin may need to approve this request depending on the server configuration.
        """
        print(f"{Colors.YELLOW}[Bot] Attempting to join group with code: {invite_code}{Colors.RESET}")
        try:
            payload = {
                "action": "join_with_code",
                "code": invite_code
            }
            response = requests.post(f"{BASE_URL}/groups", json=payload, headers=self.headers)
            data = response.json()
            if data.get("status") == "success" or data.get("status") == "pending_approval":
                print(f"{Colors.GREEN}[Bot] Join request result: {data.get('message', 'Success')}{Colors.RESET}")
            else:
                print(f"{Colors.RED}[Bot] Failed to join group: {data.get('message')}{Colors.RESET}")
        except Exception as e:
            print(f"{Colors.RED}[Bot] Error joining group: {e}{Colors.RESET}")

    def send_message(self, chat_type: str, target_id: str, content: str):
        """
        Sends a message to a specific chat (friend or group).
        """
        try:
            payload = {
                "action": "send_message",
                "chat_type": chat_type,
                "target_id": target_id,
                "content": content,
                "timestamp": int(time.time() * 1000) + self.time_offset
            }
            # We use 'data' instead of 'json' for form-data simulation or json string depending on server requirements
            response = requests.post(f"{BASE_URL}/chat", data=payload, headers={"Authorization": f"Bearer {self.api_key}"})
            data = response.json()
            if data.get("status") == "success":
                print(f"{Colors.MAGENTA}[Bot] Replied to {chat_type} {target_id}: {content}{Colors.RESET}")
            else:
                print(f"{Colors.RED}[Bot] Failed to send message: {data.get('message')}{Colors.RESET}")
        except Exception as e:
            print(f"{Colors.RED}[Bot] Error sending message: {e}{Colors.RESET}")

    def get_group_info_for_channel(self, channel_id_str: str):
        """
        Fetches the group name, member count, and channels for a given channel ID.
        """
        channel_id = int(channel_id_str.replace("channel_", ""))
        
        # 1. Fetch groups and map channels (Only if channel is not cached yet)
        if channel_id not in self._channel_to_group:
            try:
                res = requests.post(f"{BASE_URL}/groups", json={"action": "get_groups"}, headers=self.headers)
                groups_data = res.json()
                if groups_data.get("status") == "success":
                    for group in groups_data.get("groups", []):
                        for channel in group.get("channels", []):
                            self._channel_to_group[channel["id"]] = group
            except Exception as e:
                return None, 0, []
            
        group = self._channel_to_group.get(channel_id)
        if not group:
            return None, 0, []
            
        group_name = group["name"]
        group_id = group["id"]
        group_channels = group.get("channels", [])
        
        # 2. Fetch member count
        try:
            res = requests.post(f"{BASE_URL}/groups", json={"action": "get_group_members", "group_id": group_id}, headers=self.headers)
            members_data = res.json()
            member_count = len(members_data.get("members", []))
            return group_name, member_count, group_channels
        except Exception:
            return group_name, "?", group_channels

    def send_media(self, chat_type: str, target_id: str, file_path: str, is_image: bool = False, is_video: bool = False):
        """
        Sends a media file (image, video, or generic file) to a specific chat.
        """
        try:
            if not os.path.exists(file_path):
                print(f"{Colors.RED}[Bot] File not found: {file_path}{Colors.RESET}")
                return

            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            # The server restricts bot uploads to 3MB max
            if file_size_mb > 3:
                print(f"{Colors.RED}[Bot] File is too large ({file_size_mb:.2f}MB). The server limit for bots is 3MB: {file_path}{Colors.RESET}")
                return

            data = {
                "chat_type": chat_type,
                "target_id": target_id,
                "is_image": "1" if is_image else "0",
                "is_video": "1" if is_video else "0",
                "timestamp": int(time.time() * 1000) + self.time_offset
            }
            
            f = None
            if is_image:
                # The server only accepts webp images from bots
                try:
                    img = Image.open(file_path)
                    buffer = BytesIO()
                    img.save(buffer, format="WEBP")
                    buffer.seek(0)
                    files = {"media": ("image.webp", buffer, "image/webp")}
                except Exception as e:
                    print(f"{Colors.RED}[Bot] Error converting image to WebP: {e}{Colors.RESET}")
                    return
            else:
                f = open(file_path, "rb")
                files = {"media": f}

            try:
                response = requests.post(
                    f"{BASE_URL}/chat/media", 
                    data=data, 
                    files=files, 
                    headers={"Authorization": f"Bearer {self.api_key}"}
                )
            finally:
                if f is not None:
                    f.close()
                
            try:
                resp_data = response.json()
                if resp_data.get("status") == "success":
                    print(f"{Colors.MAGENTA}[Bot] Sent media to {chat_type} {target_id}: {file_path}{Colors.RESET}")
                else:
                    print(f"{Colors.RED}[Bot] Failed to send media: {resp_data.get('message')}{Colors.RESET}")
            except Exception:
                # Server returned an HTML error page (e.g., 413 Payload Too Large or 500 Internal Error)
                print(f"{Colors.RED}[Bot] Server rejected the file (HTTP {response.status_code}). Maybe it's too large?{Colors.RESET}")
        except Exception as e:
            print(f"{Colors.RED}[Bot] Error sending media: {e}{Colors.RESET}")

    def start_listening(self):
        """
        Connects to the Server-Sent Events (SSE) endpoint to listen for real-time messages
        and events. It auto-replies to any message that is not sent by itself.
        """
        print(f"{Colors.CYAN}[Bot] Connecting to real-time events (SSE)...{Colors.RESET}")
        self._is_listening = True
        
        def listen_worker():
            try:
                # We need to pass the Authorization header, but some requests streaming might require custom handling.
                # Using standard requests stream and sseclient.
                self._sse_response = requests.get(f"{BASE_URL}/chat/sse", headers=self.headers, stream=True)
                self._sse_response.raise_for_status()

                client = sseclient.SSEClient(self._sse_response)
                print(f"{Colors.GREEN}[Bot] Connected! Listening for messages... (Press Ctrl+C to stop){Colors.RESET}")

                for event in client.events():
                    if not self._is_listening:
                        break
                    
                    if event.event == "new_message":
                        try:
                            msg_data = json.loads(event.data)
                            sender_id = msg_data.get("userId")
                            chat_id = msg_data.get("chat_id")
                            chat_type = msg_data.get("chat_type")
                            content = msg_data.get("content", "")
                            
                            # Do not reply to our own messages
                            if sender_id == self.user_data["id"]:
                                continue
                                
                            print(f"{Colors.BOLD}[Incoming]{Colors.RESET} [{chat_type}:{chat_id}] {Colors.CYAN}{msg_data.get('name')}:{Colors.RESET} {content}")
                            
                            # Extract the target ID
                            target_id = ""
                            if chat_type == "friend":
                                target_id = str(sender_id)
                            elif chat_type == "group":
                                target_id = str(chat_id).replace("channel_", "")
                            
                            # Auto-reply logic
                            if target_id:
                                content_lower = content.strip().lower()
                                if content_lower == "!png":
                                    self.send_media(chat_type, target_id, "media/example.png", is_image=True)
                                elif content_lower == "!file":
                                    self.send_media(chat_type, target_id, "media/example.txt")
                                # elif content_lower == "!video":
                                #     self.send_media(chat_type, target_id, "media/example.mp4", is_video=True)
                                elif content_lower == "!info":
                                    if chat_type == "group":
                                        g_name, g_members, g_channels = self.get_group_info_for_channel(chat_id)
                                        if g_name:
                                            reply_text = f"🤖 Group Info\nName: {g_name}\nMembers: {g_members}\nChannels:\n"
                                            for ch in g_channels:
                                                reply_text += f"- {ch.get('name')} (ID: {ch.get('id')})\n"
                                        else:
                                            reply_text = "Could not fetch group info."
                                    else:
                                        reply_text = "This command only works in groups."
                                    self.send_message(chat_type, target_id, reply_text)
                                    
                                elif content_lower == "!announcement":
                                    if chat_type == "group":
                                        channel_id_int = int(chat_id.replace("channel_", ""))
                                        # Ensure group is loaded
                                        self.get_group_info_for_channel(chat_id)
                                        grp = self._channel_to_group.get(channel_id_int)
                                        if grp:
                                            g_id = str(grp["id"])
                                            self._announcements[g_id] = str(channel_id_int)
                                            self._save_announcements()
                                            reply_text = "✅ Announcements (joins, leaves, kicks) for this group will now be sent to this channel."
                                        else:
                                            reply_text = "❌ Failed to set announcement channel (could not resolve group)."
                                    else:
                                        reply_text = "This command only works in groups."
                                    self.send_message(chat_type, target_id, reply_text)
                                else:
                                    # Frontend tagging system uses the format: <@USER_ID:USERNAME>
                                    # This automatically highlights and tags the user in the client.
                                    reply_text = f"Hello <@{msg_data.get('userId')}:{msg_data.get('name')}>, I am a bot! You said: '{content}'"
                                    self.send_message(chat_type, target_id, reply_text)

                        except json.JSONDecodeError:
                            pass
                    
                    elif event.event in ["user_joined_group", "user_left_group", "member_kicked"]:
                        try:
                            data = json.loads(event.data)
                            u_name = data.get("username", "Biri")
                            g_id = data.get("group_id")
                            
                            if event.event == "member_kicked":
                                u_id = data.get("target_user_id")
                            else:
                                u_id = data.get("user_id")
                            
                            if str(u_id) != str(self.user_data.get("id", "")):
                                # Prevent double message for kicks
                                if event.event == "member_kicked":
                                    self._recently_kicked.add((g_id, u_id))
                                elif event.event == "user_left_group":
                                    if (g_id, u_id) in self._recently_kicked:
                                        self._recently_kicked.remove((g_id, u_id))
                                        continue # skip announcing 'left' because we already announced 'kicked'
                                        
                                target_channel = None
                                
                                channels = data.get("channels", [])
                                
                                # 1. Check user configured announcements.json
                                saved_channel = self._announcements.get(str(g_id))
                                if saved_channel:
                                    # Verify the saved channel hasn't been deleted
                                    channel_exists = False
                                    for ch in channels:
                                        ch_id = str(ch["id"] if isinstance(ch, dict) else ch)
                                        if ch_id == saved_channel:
                                            channel_exists = True
                                            break
                                            
                                    if channel_exists:
                                        target_channel = saved_channel
                                    else:
                                        # Channel was deleted! Clean it up from JSON
                                        del self._announcements[str(g_id)]
                                        self._save_announcements()
                                
                                if not target_channel:
                                    # 2. Fallback to the first channel in the event payload
                                    if channels:
                                        target_channel = str(channels[0]["id"] if isinstance(channels[0], dict) else channels[0])
                                        
                                    # 3. Ultimate fallback: find any cached channel for this group
                                    if not target_channel:
                                        for ch, grp in self._channel_to_group.items():
                                            if grp["id"] == g_id:
                                                target_channel = str(ch)
                                                break
                                            
                                if target_channel:
                                    if event.event == "user_joined_group":
                                        msg = f"👋 Welcome to the group, <@{u_id}:{u_name}>!"
                                    elif event.event == "user_left_group":
                                        msg = f"🚶‍♂️ {u_name} left the group."
                                    elif event.event == "member_kicked":
                                        msg = f"👢 {u_name} was kicked from the group."
                                        
                                    print(f"{Colors.YELLOW}[Bot] Group Event: {msg}{Colors.RESET}")
                                    self.send_message("group", target_channel, msg)
                        except Exception as e:
                            print(f"{Colors.RED}[Bot] Event parse error: {e}{Colors.RESET}")

                    elif event.event == "connected":
                        print(f"{Colors.GREEN}[Bot] SSE Stream initialized.{Colors.RESET}")
                        
            except Exception as e:
                # Don't print error if it's just the connection being closed intentionally
                err_str = str(e).lower()
                if "closed" not in err_str and "nonetype" not in err_str and "read" not in err_str:
                    print(f"{Colors.RED}[Bot] SSE connection error: {e}{Colors.RESET}")
                
        # Start the listener in a daemon thread
        listener_thread = threading.Thread(target=listen_worker, daemon=True)
        listener_thread.start()
        
        try:
            # Main thread waits and can instantly catch Ctrl+C (KeyboardInterrupt)
            while listener_thread.is_alive():
                time.sleep(0.5)
        except KeyboardInterrupt:
            print(f"\n{Colors.YELLOW}[Bot] Stopped listening. Returning to main menu...{Colors.RESET}")
            self._is_listening = False
            
            # Close the response in a background thread to prevent the 'requests' library from blocking for seconds
            if hasattr(self, '_sse_response') and self._sse_response:
                def force_close():
                    try:
                        self._sse_response.close()
                    except Exception:
                        pass
                threading.Thread(target=force_close, daemon=True).start()


def main():
    print(f"{Colors.CYAN}{Colors.BOLD}=================================={Colors.RESET}")
    print(f"{Colors.CYAN}{Colors.BOLD}       Rooila Bot Interface       {Colors.RESET}")
    print(f"{Colors.CYAN}{Colors.BOLD}=================================={Colors.RESET}")
    
    api_key = input(f"{Colors.YELLOW}Enter your Bot API Key: {Colors.RESET}").strip()
    if not api_key:
        print(f"{Colors.RED}API Key is required. Exiting...{Colors.RESET}")
        sys.exit(1)

    bot = RooilaBot(api_key)
    
    if not bot.login():
        sys.exit(1)

    while True:
        print(f"\n{Colors.MAGENTA}--- Main Menu ---{Colors.RESET}")
        print("1. Join a Group (Invite Code)")
        print("2. Start Listening & Auto-Replying")
        print("3. Exit")
        
        choice = input(f"{Colors.YELLOW}Select an option (1-3): {Colors.RESET}").strip()
        
        if choice == "1":
            code = input(f"{Colors.YELLOW}Enter Group Invite Code: {Colors.RESET}").strip()
            if code:
                bot.join_group(code)
        elif choice == "2":
            bot.start_listening()
        elif choice == "3":
            print(f"{Colors.CYAN}Exiting...{Colors.RESET}")
            os._exit(0)
        else:
            print(f"{Colors.RED}Invalid option. Try again.{Colors.RESET}")

if __name__ == "__main__":
    main()
