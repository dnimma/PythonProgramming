
from game_logic import GameEngine

def main():
    name = input("Enter player name: ").strip() or "Player"
    game = GameEngine(name)
    print("\nWelcome to Smart Text Adventure Game")
    print(game.describe_current_room())
    print("Type 'help' to see commands.\n")

    while not game.player.game_over:
        command = input("Enter command: ")
        if command.strip().lower() == "wrong puzzle":
            print(game.fail_puzzle_attempt())
            continue
        try:
            result = game.process_command(command)
            print(result)
            if game.ai_messages:
                for msg in game.ai_messages:
                    print(msg)
        except Exception as e:
            print("Error:", e)

    print("\nFinal status:", game.get_status())

if __name__ == "__main__":
    main()
