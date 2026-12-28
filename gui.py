# Environmental Programming - Project 5
# GUI (optional task): a small window to run main.py without typing commands
#
# HOW TO RUN: put gui.py in the same folder as main.py, then run:  python gui.py
# The window lets you choose the project folder (the folder that contains
# Land_Cover_images and Optical_images), runs main.py on it, and shows its messages.


import os
import runpy                                   # runs another Python file (main.py)
import contextlib                              # redirect_stdout: send print() to the window
import tkinter as tk                           # the window and its buttons
from tkinter import filedialog, messagebox, scrolledtext

import matplotlib
matplotlib.use("Agg")                          # main.py only saves figures; no plot windows

main_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")


class TextBoxWriter:
    """Sends everything that print() writes to the message box of the window."""

    def __init__(self, text_box):
        self.text_box = text_box

    def write(self, text):
        self.text_box.insert(tk.END, text)
        self.text_box.see(tk.END)              # scroll down to the newest line
        self.text_box.update()                 # show the new line straight away

    def flush(self):                           # needed by print(), nothing to do here
        pass


def choose_folder():
    """Let the user pick the project folder."""
    folder = filedialog.askdirectory(title="Choose the project folder")
    if folder:                                 # empty if the user clicked Cancel
        folder_text.set(folder)


def run_analysis():
    """Run main.py in the chosen folder and show its messages."""
    folder = folder_text.get()
    if not os.path.isdir(folder):
        messagebox.showerror("Folder not found", f"This folder does not exist:\n{folder}")
        return

    message_box.delete("1.0", tk.END)          # clear the messages of an earlier run
    run_button.config(state=tk.DISABLED)       # no second click while it runs
    old_folder = os.getcwd()
    os.chdir(folder)                           # main.py uses the current folder
    try:
        with contextlib.redirect_stdout(TextBoxWriter(message_box)):
            runpy.run_path(main_file, run_name="__main__")
        messagebox.showinfo("Finished", "The analysis is finished.\nResults are in the Output folder.")
    except Exception as error:                 # for example a missing input folder
        messagebox.showerror("Error", f"The analysis stopped:\n{error}")
    finally:                                   # always done, with or without an error
        os.chdir(old_folder)
        run_button.config(state=tk.NORMAL)


def open_output_folder():
    """Open the Output folder in File Explorer (Windows)."""
    output_folder = os.path.join(folder_text.get(), "Output")
    if not os.path.isdir(output_folder):
        messagebox.showinfo("No results yet", "Run the analysis first.")
        return
    try:
        os.startfile(output_folder)            # only exists on Windows
    except AttributeError:
        messagebox.showinfo("Output folder", output_folder)


# --- The window ---
window = tk.Tk()
window.title("NDVI and SAVI analysis")
window.geometry("760x520")

folder_text = tk.StringVar(value=os.path.dirname(main_file))    # start with the folder of main.py

tk.Label(window, text="NDVI and SAVI analysis", font=("Arial", 16, "bold")).pack(pady=(12, 4))
tk.Label(window, text="Choose the folder that contains Land_Cover_images and Optical_images.").pack()

folder_row = tk.Frame(window)
folder_row.pack(fill=tk.X, padx=12, pady=8)
tk.Label(folder_row, text="Project folder:").pack(side=tk.LEFT)
tk.Entry(folder_row, textvariable=folder_text).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
tk.Button(folder_row, text="Choose folder", command=choose_folder).pack(side=tk.LEFT)

button_row = tk.Frame(window)
button_row.pack(pady=4)
run_button = tk.Button(button_row, text="Run analysis", width=18, command=run_analysis)
run_button.pack(side=tk.LEFT, padx=6)
tk.Button(button_row, text="Open output folder", width=18, command=open_output_folder).pack(side=tk.LEFT, padx=6)

tk.Label(window, text="Messages (the window may not respond for about a minute while it runs):").pack(anchor=tk.W, padx=12)
message_box = scrolledtext.ScrolledText(window, height=18, font=("Consolas", 9))
message_box.pack(fill=tk.BOTH, expand=True, padx=12, pady=(2, 12))

window.mainloop()                              # keep the window open until it is closed
