
import tkinter as tk
from tkinter import ttk, messagebox
from game_logic import GameEngine

class GameGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Text Adventure Game - GUI Bonus")
        self.root.geometry("900x600")

        self.game = GameEngine("GUI Player")

        main = ttk.Frame(root, padding=10)
        main.pack(fill="both", expand=True)

        left = ttk.Frame(main)
        left.pack(side="left", fill="both", expand=True)

        right = ttk.Frame(main, width=250)
        right.pack(side="right", fill="y")

        ttk.Label(left, text="Game Output", font=("Arial", 14, "bold")).pack(anchor="w")
        self.output = tk.Text(left, wrap="word", height=25, width=70)
        self.output.pack(fill="both", expand=True, pady=5)

        command_frame = ttk.Frame(left)
        command_frame.pack(fill="x", pady=5)

        self.command_var = tk.StringVar()
        self.entry = ttk.Entry(command_frame, textvariable=self.command_var)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda event: self.run_command())

        ttk.Button(command_frame, text="Run Command", command=self.run_command).pack(side="left", padx=5)

        btn_frame = ttk.Frame(left)
        btn_frame.pack(fill="x", pady=5)

        for cmd in ["north", "south", "east", "west", "look", "attack", "inventory", "use potion", "save", "load"]:
            ttk.Button(btn_frame, text=cmd.title(), command=lambda c=cmd: self.quick_command(c)).pack(side="left", padx=2, pady=2)

        ttk.Label(right, text="Player Panel", font=("Arial", 14, "bold")).pack(anchor="w", pady=(0, 5))

        self.stats_label = ttk.Label(right, text="", justify="left")
        self.stats_label.pack(anchor="w", pady=5)

        ttk.Label(right, text="Inventory", font=("Arial", 11, "bold")).pack(anchor="w")
        self.inventory_list = tk.Listbox(right, height=8)
        self.inventory_list.pack(fill="x", pady=5)

        ttk.Button(right, text="Refresh Status", command=self.refresh_side_panel).pack(fill="x", pady=2)
        ttk.Button(right, text="Trigger Puzzle Failure Hint", command=self.trigger_hint).pack(fill="x", pady=2)
        ttk.Button(right, text="Quit Game", command=self.quit_game).pack(fill="x", pady=10)

        self.write("Welcome to the GUI version of Smart Text Adventure Game.")
        self.write(self.game.describe_current_room())
        self.refresh_side_panel()

    def write(self, text):
        self.output.insert("end", text + "\n\n")
        self.output.see("end")

    def quick_command(self, command):
        self.command_var.set(command)
        self.run_command()

    def run_command(self):
        command = self.command_var.get().strip()
        if not command:
            return
        try:
            result = self.game.process_command(command)
            self.write(f"> {command}\n{result}")
            if self.game.ai_messages:
                for msg in self.game.ai_messages:
                    self.write(msg)
            self.refresh_side_panel()
            if self.game.player.game_over:
                messagebox.showinfo("Game Over", "The game has ended.")
        except Exception as e:
            messagebox.showerror("Error", str(e))
        finally:
            self.command_var.set("")

    def trigger_hint(self):
        try:
            msg = self.game.fail_puzzle_attempt()
            self.write("AI Test Trigger\n" + msg)
            if self.game.ai_messages:
                for m in self.game.ai_messages:
                    self.write(m)
            self.refresh_side_panel()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def refresh_side_panel(self):
        status = self.game.get_status()
        self.stats_label.config(
            text=(
                f"Player: {status['player']}\n"
                f"Health: {status['health']}\n"
                f"Score: {status['score']}\n"
                f"Room: {status['room']}\n"
                f"Moves: {status['ai_tracker']['moves']}\n"
                f"Combat Wins: {status['ai_tracker']['combat_wins']}\n"
                f"Combat Losses: {status['ai_tracker']['combat_losses']}"
            )
        )
        self.inventory_list.delete(0, "end")
        for item in status["inventory"]:
            self.inventory_list.insert("end", item)

    def quit_game(self):
        if not self.game.player.game_over:
            self.game.save_result_to_db()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = GameGUI(root)
    root.mainloop()
