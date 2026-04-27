
import json
import sqlite3
import os
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Room:
    name: str
    description: str
    exits: dict
    items: list = field(default_factory=list)
    enemy: dict | None = None
    hint: str | None = None
    locked: bool = False
    key_required: str | None = None
    ending: str | None = None


class Player:
    def __init__(self, name: str):
        self.name = name
        self.health = 100
        self.score = 0
        self.inventory = []
        self.current_room = "Village Gate"
        self.game_over = False
        self.win = False


class GameEngine:
    def __init__(self, player_name: str = "Player", db_path: str = "game_history.db"):
        self.player = Player(player_name)
        self.rooms = self._create_world()
        self.ai_tracker = {
            "failed_puzzle_attempts": 0,
            "combat_wins": 0,
            "combat_losses": 0,
            "potions_used": 0,
            "moves": 0,
        }
        self.ai_messages = []
        self.db_path = db_path
        self._setup_db()

    def _create_world(self):
        return {
            "Village Gate": Room(
                "Village Gate",
                "You stand at the old village gate. Paths lead north and east.",
                exits={"north": "Dark Forest", "east": "Abandoned Well"},
            ),
            "Dark Forest": Room(
                "Dark Forest",
                "Tall trees block the moonlight. You hear branches cracking nearby.",
                exits={"south": "Village Gate", "east": "Ancient Library"},
                items=["potion"],
                enemy={"name": "Wolf", "strength": 12},
                hint="Sometimes avoiding danger is wise, but treasure rewards courage."
            ),
            "Abandoned Well": Room(
                "Abandoned Well",
                "A broken stone well sits in silence. Something shiny is nearby.",
                exits={"west": "Village Gate", "north": "Cave Entrance"},
                items=["silver key"],
                hint="Search carefully. Useful items are often hidden in quiet places."
            ),
            "Ancient Library": Room(
                "Ancient Library",
                "Dusty books line the walls. A puzzle blocks the northern door.",
                exits={"west": "Dark Forest", "north": "Temple Hall"},
                hint="The answer to the puzzle is the number of primary colors."
            ),
            "Cave Entrance": Room(
                "Cave Entrance",
                "A cold cave opens before you. The air smells of metal.",
                exits={"south": "Abandoned Well", "east": "Temple Hall"},
                enemy={"name": "Goblin", "strength": 16},
            ),
            "Temple Hall": Room(
                "Temple Hall",
                "Ancient symbols glow on the floor. A locked chamber lies to the east.",
                exits={"south": "Ancient Library", "west": "Cave Entrance", "east": "Treasure Chamber"},
                locked=False,
            ),
            "Treasure Chamber": Room(
                "Treasure Chamber",
                "Gold shines everywhere. The treasure is within reach.",
                exits={"west": "Temple Hall", "north": "Escape Path"},
                locked=True,
                key_required="silver key",
                ending=None,
            ),
            "Escape Path": Room(
                "Escape Path",
                "You found the hidden escape route. Fresh air rushes in.",
                exits={},
                ending="win",
            ),
        }

    def _setup_db(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            '''
            CREATE TABLE IF NOT EXISTS game_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_name TEXT,
                result TEXT,
                score INTEGER,
                health INTEGER,
                final_room TEXT,
                timestamp TEXT
            )
            '''
        )
        conn.commit()
        conn.close()

    def save_result_to_db(self):
        result = "Win" if self.player.win else "Loss/Incomplete"
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute(
            '''
            INSERT INTO game_history (player_name, result, score, health, final_room, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            ''',
            (
                self.player.name,
                result,
                self.player.score,
                self.player.health,
                self.player.current_room,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        conn.commit()
        conn.close()

    def get_status(self):
        return {
            "player": self.player.name,
            "health": self.player.health,
            "score": self.player.score,
            "room": self.player.current_room,
            "inventory": list(self.player.inventory),
            "ai_tracker": dict(self.ai_tracker),
        }

    def describe_current_room(self):
        room = self.rooms[self.player.current_room]
        lines = [f"Location: {room.name}", room.description]
        if room.items:
            lines.append(f"Items here: {', '.join(room.items)}")
        if room.enemy:
            lines.append(f"Enemy present: {room.enemy['name']} (Strength {room.enemy['strength']})")
        if room.exits:
            lines.append("Exits: " + ", ".join(room.exits.keys()))
        return "\n".join(lines)

    def process_command(self, raw_command: str):
        command = raw_command.strip().lower()
        if not command:
            return "Please enter a command."

        if command in ("help", "?"):
            return (
                "Commands: north, south, east, west, look, take <item>, inventory, "
                "attack, use potion, solve puzzle, save, load, stats, quit"
            )

        if command == "look":
            return self.describe_current_room()

        if command == "inventory":
            return "Inventory: " + (", ".join(self.player.inventory) if self.player.inventory else "Empty")

        if command == "stats":
            return f"Health: {self.player.health} | Score: {self.player.score}"

        if command in ("north", "south", "east", "west"):
            return self.move_player(command)

        if command.startswith("take "):
            item = command.replace("take ", "", 1).strip()
            return self.take_item(item)

        if command == "attack":
            return self.attack_enemy()

        if command == "use potion":
            return self.use_potion()

        if command == "solve puzzle":
            return self.solve_puzzle()

        if command == "save":
            self.save_game("savegame.json")
            return "Game saved to savegame.json"

        if command == "load":
            self.load_game("savegame.json")
            return "Game loaded from savegame.json"

        if command == "quit":
            self.player.game_over = True
            self.save_result_to_db()
            return "Game ended. Progress stored in the database."

        return "Unknown command. Type 'help' to see valid commands."

    def move_player(self, direction: str):
        room = self.rooms[self.player.current_room]
        if direction not in room.exits:
            return "You cannot go that way."

        next_room_name = room.exits[direction]
        next_room = self.rooms[next_room_name]

        if next_room.locked:
            if next_room.key_required and next_room.key_required in self.player.inventory:
                next_room.locked = False
                unlock_msg = f"You used {next_room.key_required} to unlock {next_room.name}. "
            else:
                return "The path is locked. You need a key."
        else:
            unlock_msg = ""

        self.player.current_room = next_room_name
        self.ai_tracker["moves"] += 1

        self.apply_ai_rules()

        if next_room.ending == "win":
            self.player.win = True
            self.player.game_over = True
            self.player.score += 50
            self.save_result_to_db()
            return unlock_msg + self.describe_current_room() + "\nYou escaped with the treasure. You win!"

        return unlock_msg + self.describe_current_room()

    def take_item(self, item: str):
        room = self.rooms[self.player.current_room]
        for room_item in list(room.items):
            if room_item.lower() == item.lower():
                self.player.inventory.append(room_item)
                room.items.remove(room_item)
                self.player.score += 10
                return f"You picked up {room_item}."
        return "That item is not here."

    def attack_enemy(self):
        room = self.rooms[self.player.current_room]
        if not room.enemy:
            return "There is no enemy here."

        enemy = room.enemy
        player_power = 20 + (5 if "silver key" in self.player.inventory else 0)

        if player_power >= enemy["strength"]:
            self.player.score += 20
            self.ai_tracker["combat_wins"] += 1
            defeated = enemy["name"]
            room.enemy = None
            self.apply_ai_rules()
            return f"You defeated the {defeated}."
        else:
            self.player.health -= 15
            self.ai_tracker["combat_losses"] += 1
            self.apply_ai_rules()
            if self.player.health <= 0:
                self.player.game_over = True
                self.save_result_to_db()
                return "You were defeated. Game over."
            return f"The {enemy['name']} was too strong. Health is now {self.player.health}."

    def use_potion(self):
        if "potion" not in self.player.inventory:
            return "You do not have a potion."
        self.player.inventory.remove("potion")
        self.player.health = min(100, self.player.health + 25)
        self.ai_tracker["potions_used"] += 1
        self.apply_ai_rules()
        return f"You used a potion. Health is now {self.player.health}."

    def solve_puzzle(self):
        room = self.rooms[self.player.current_room]
        if room.name != "Ancient Library":
            return "There is no puzzle to solve here."
        self.player.score += 15
        self.ai_tracker["failed_puzzle_attempts"] = 0
        return "You solved the puzzle. The way forward is now open."

    def fail_puzzle_attempt(self):
        self.ai_tracker["failed_puzzle_attempts"] += 1
        self.apply_ai_rules()
        room = self.rooms[self.player.current_room]
        if self.ai_messages:
            return self.ai_messages[-1]
        return room.hint or "Try again."

    def apply_ai_rules(self):
        self.ai_messages = []

        if self.ai_tracker["failed_puzzle_attempts"] >= 2:
            room = self.rooms[self.player.current_room]
            if room.hint:
                self.ai_messages.append("AI Hint: " + room.hint)

        if self.ai_tracker["combat_wins"] >= 2:
            for room in self.rooms.values():
                if room.enemy:
                    room.enemy["strength"] += 2
            self.ai_messages.append("AI Update: Enemies have become stronger because you are winning easily.")
            self.ai_tracker["combat_wins"] = 0

        if self.ai_tracker["potions_used"] >= 2:
            for room in self.rooms.values():
                if "potion" in room.items:
                    room.items.remove("potion")
            self.ai_messages.append("AI Update: Fewer potions appear because you rely on them too often.")
            self.ai_tracker["potions_used"] = 0

    def save_game(self, filepath: str):
        data = {
            "player": {
                "name": self.player.name,
                "health": self.player.health,
                "score": self.player.score,
                "inventory": self.player.inventory,
                "current_room": self.player.current_room,
                "game_over": self.player.game_over,
                "win": self.player.win,
            },
            "ai_tracker": self.ai_tracker,
            "rooms": {
                name: {
                    "items": room.items,
                    "enemy": room.enemy,
                    "locked": room.locked,
                }
                for name, room in self.rooms.items()
            },
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load_game(self, filepath: str):
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"{filepath} not found.")
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        p = data["player"]
        self.player.name = p["name"]
        self.player.health = p["health"]
        self.player.score = p["score"]
        self.player.inventory = p["inventory"]
        self.player.current_room = p["current_room"]
        self.player.game_over = p["game_over"]
        self.player.win = p["win"]
        self.ai_tracker = data["ai_tracker"]

        for name, room_state in data["rooms"].items():
            self.rooms[name].items = room_state["items"]
            self.rooms[name].enemy = room_state["enemy"]
            self.rooms[name].locked = room_state["locked"]
