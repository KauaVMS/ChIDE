from tkinter.filedialog import *
import tkinter as otk
import customtkinter as tk
import threading
from subprocess import run, Popen, PIPE, CREATE_NO_WINDOW, STDOUT
import os
import sys
import re
import json

# General Variables

files = {
	"file": [],
	"text": [],
	"button": [],
	"project": [],
	"language": []
}
currentfile = -1

# Language Management

keywords = {}
colors = []
startcommand = ""
commentmarker = []

languages = []

# Terminal

commandcontext = []
commandindex = 0
PROMPT_RE = re.compile(r'^[A-Z]:\\.*>')

for j in os.listdir(path = "Languages"):
	with open(f"Languages/{j}", "r") as f:
		data = json.load(f)
		languages.append(data)

def AddToArray(file, proj):
	#Adds a file to the matrix

	lang = None

	for l in languages:
		print(l["name"])
		if file.name.split(".")[-1] in l["extensions"]:
			lang = languages.index(l)
	
	files["file"].append(file)
	files["text"].append(file.read().replace("    ", "\t"))

	num = len(files["button"])
		
	files["button"].append(tk.CTkButton(top, text=re.split(r"[/\\]", file.name)[-1], fg_color = "#29213b", hover_color = "#302940", command = lambda: LoadFile(num)))
	files["button"][num].pack(side = tk.LEFT, padx=2, pady=0)

	files["project"].append(proj)

	files["language"].append(lang)

	LoadFile(num)

def OpenFile():
	#Request a file
	
	file = askopenfile(mode='r')
	
	if file is not None and not file in files["file"]:
		if file.name.split(".")[-1] == "csproj":
			dirpath = os.path.dirname(file.name)
			
			for f in os.listdir(path = dirpath):
				if f.split(".")[-1] == "cs":
					AddToArray(open(f"{dirpath}/{f}", "r"), file)
		else:
			AddToArray(file, None)

def LoadFile(num):
	# Load file's text

	global currentfile, keywords

	if currentfile != -1:
		files["button"][currentfile].configure(fg_color = "#29213b")
	
	currentfile = num

	files["button"][currentfile].configure(fg_color = "#201c29")

	if not files["language"][currentfile] is None:
		keywords = {}
		LoadLanguage(languages[files["language"][currentfile]])

	print(files["language"][currentfile])
	
	entry.delete(1.0, tk.END)
	entry.insert(tk.INSERT, files["text"][num])

	UpdateLineCount()
	Highlights(True)

def LoadLanguage(lang):
	global keywords, colors, commentmarker, startcommand

	keywords = {}

	for kc, kw in enumerate(lang["keywords"]):
		for word in kw:
			keywords[word] = lang["colors"][kc]
	commentmarker = lang["commentmarker"]
	startcommand = lang["startcommand"]

def KeyPress(event):
	if event.keysym == "F5" and currentfile != -1:
		SaveToFile()
		threading.Thread(target=RunProgram).start()
		return
	
	canvas.after(0, lambda: CKeyPress(event))

def RunProgram():
	if files["project"][currentfile] is None:
		run(startcommand.replace('?f', files['file'][currentfile].name))
	else:
		run(f"dotnet run --project {files['project'][currentfile].name} & pause")
	
def CKeyPress(event):
	suggestion.place_forget()
	bracks = {"{": "}", "[": "]", "(": ")", "<": ">"}

	if event.char in bracks:
		entry.insert("insert", bracks[event.char])
		entry.mark_set("insert", f"insert - 1c")
	elif currentfile != -1:
		SaveToArray(event)

		if keywords:
			TextPred((event.keysym=="Tab"))
			canvas.after(0, Highlights)

	

	UpdateLineCount()

def UpdateLineCount():
	lineCounter.configure(state="normal")
	lineCounter.delete("1.0", "end")
	strCount = ""

	for i in range(int(entry.index("end-1c").split(".")[0])):
		if i != 0:
			strCount += "\n"
			
		strCount += str(i+1)

	lineCounter.insert("end", strCount, "center")
	lineCounter.configure(state="disabled")

	first, last = entry.yview()
	
	lineCounter.yview_moveto(first)

def UpdateLineScroll(first, last):
	lineCounter.yview_moveto(first)

def SaveToArray(event):
	#Saves text into the matrix
	
	if entry.get(1.0, "end") != files["text"][currentfile]:
		if event.keysym == "Return":
			linenum = int(entry.index(tk.INSERT).split(".")[0]) - 1
			spaces = re.match(r"\s*", entry.get(str(linenum)+".0",str(linenum)+".0 lineend")).group()
			entry.insert(entry.index(tk.INSERT), spaces)
			
		files["text"][currentfile] = entry.get(1.0, "end")
		
		if files["button"][currentfile].cget("text")[-1] != "*":
			files["button"][currentfile].configure(text = files["button"][currentfile].cget("text") + "*")

def SaveToFile(event=False):
	#Saves text into the file

	with open(files["file"][currentfile].name, "w") as writableversion:
		writableversion.write(files["text"][currentfile])
		
		if files["button"][currentfile].cget("text")[-1] == "*":
				files["button"][currentfile].configure(text = files["button"][currentfile].cget("text")[:-1])

def Highlights(fulltext = False):
	if fulltext:
		start = "1.0"
		end = "end"
	else:
		start = "insert linestart"
		end = "insert lineend"
	
	for tag in entry.tag_names():
		if tag != "sel":
			entry.tag_remove(tag, start, end)
	
	fulltext = entry.get(start, end)
	state = ""
	startindex = 0
	count = 0

	acc = ""

	while count < len(fulltext):
		if fulltext[count].isalpha():
			startindex = count

			while count < len(fulltext) and (fulltext[count].isalnum() or fulltext[count] == "_"):
				count += 1
			
			if fulltext[startindex:count] in keywords:
					entry.tag_add(keywords[fulltext[startindex:count]], f"{start}+{startindex}c", f"{start}+{count}c")

			count -= 1
		elif fulltext[count] == '"' or fulltext[count] == "'":
			startindex = count
			
			strType = fulltext[count]
			count += 1
			
			while count < len(fulltext) and fulltext[count]!= strType or fulltext[count-1] == '\\':
				count += 1

			entry.tag_add("red", f"{start}+{startindex}c", f"{start}+{count+1}c")
		else:
			for cm in commentmarker:
				if fulltext[count:count+len(cm)] == cm:
					startindex = count
					
					while count < len(fulltext) and fulltext[count] != "\n":
						count += 1

					entry.tag_add("green", f"{start}+{startindex}c", f"{start}+{count}c")

		count += 1	


def TextPred(tabbed):
	endind = entry.index(tk.INSERT)

	if (tabbed):
		endind += "-1c"
	
	test = re.split(r'[()., \r\n\t]',entry.get(1.0, endind))[-1]
	textver = ""

	if test=="":
		return

	thinglist = []

	for k in keywords.keys():
		if k[0:len(test)] == test:
			thinglist.append(k)

			if textver != "":
				textver += "\n"

			textver += k

	if len(thinglist) != 0:
		xb, yb, w, h = entry.bbox(tk.INSERT)
		suggestion.place(x=xb, y=yb+4*h)
		suggestion.configure(text=textver)

		if tabbed:
			suggestion.place_forget()
			entry.delete(f"insert-{len(test) + 1}c", entry.index(tk.INSERT))
			entry.insert(entry.index(tk.INSERT), thinglist[0] + " ")

def DeleteLine(event):
	entry.delete("insert linestart", "insert lineend")

	Highlights(True)

def ReplaceOcc(event):
	dialog = tk.CTkInputDialog(text="Replace:", title="Replace...")
	tofind = dialog.get_input()
	dialog = tk.CTkInputDialog(text="With:", title="Replace...")
	toreplace = dialog.get_input()

	if entry.tag_ranges("sel"):
		start = entry.index(tk.SEL_FIRST)
		last = entry.index(tk.SEL_LAST)
	else:
		start = "1.0"
		last = "end"

	newcontent = entry.get(start, last).replace(tofind, toreplace)
	entry.delete(start, last)
	entry.insert(start, newcontent)

	Highlights(True)

def GoToLine(event):
	dialog = tk.CTkInputDialog(text="Go to line:", title="Go to line...")
	line = dialog.get_input()

	if line.isnumeric():
		entry.see(f"{line}.0")
		entry.tag_add(f"sel", f"{line}.0", f"{line}.0 lineend")

def ConsoleExecute(event):
	global commandindex
	
	if event.keysym=="Up":
		commandindex -= 1

		if commandindex < 0:
			commandindex = 0
		else:
			consoleentry.delete(0, "end")
			consoleentry.insert(0, commandcontext[commandindex])
		
	if event.keysym=="Down":
		commandindex += 1
		
		consoleentry.delete(0, "end")

		if commandindex >= len(commandcontext):
			commandindex = len(commandcontext)
		else:
			consoleentry.insert(0, commandcontext[commandindex])
	
	if event.keysym=="Return":
		shell.stdin.write(consoleentry.get() + "\n")
		shell.stdin.flush()

		console.insert("end", ">>> " + consoleentry.get() + "\n")
		commandcontext.append(consoleentry.get())
		commandindex = len(commandcontext)
		consoleentry.delete(0, "end")

def ConsoleReadOut():
	line = shell.stdout.readline().strip()
	if line:
		canvas.after(0, lambda l=re.sub(PROMPT_RE, '', line): ConsolePrintOut(l))

	canvas.after(50, threading.Thread(target=ConsoleReadOut).start)

def ConsolePrintOut(toPrint):
	console.insert("end", toPrint + "\n")
	console.see("end")

# Popen Console Shell

kwargs = {}
if sys.platform == "win32":
    kwargs["creationflags"] = CREATE_NO_WINDOW

shell = Popen(
    "cmd /Q" if sys.platform == "win32" else "/bin/bash",
    stdin=PIPE,
    stdout=PIPE,
    stderr=STDOUT,
    text=True,
    bufsize=1,
    **kwargs
)

# Layout

canvas = tk.CTk(fg_color = "#14121a")
canvas.after(0, lambda: canvas.state("zoomed"))
canvas.title("ChIDE")

if sys.platform.startswith("win"):
    canvas.wm_iconbitmap()

canvas._icon = otk.PhotoImage(file=os.path.join(os.path.dirname(os.path.abspath(__file__)), "Images/ChIDE.png"))
canvas.iconphoto(True, canvas._icon)

top = tk.CTkScrollableFrame(canvas, height=30, fg_color="#14121a", bg_color="#14121a", orientation="horizontal", border_width=0, corner_radius=0)
top.pack(fill = "x", side = tk.TOP, padx=0, pady=0)

consoleentry = tk.CTkEntry(canvas, fg_color = "#201c29", text_color = "#FFFFFF")
consoleentry.pack(side=tk.BOTTOM, fill = tk.X)

console = tk.CTkTextbox(canvas, fg_color = "#14121a", text_color = "#FFFFFF", height=128)
console.pack(side=tk.BOTTOM, fill = tk.X)

console.insert("end", "- ChIDE V5 : Console -\n\n")

b1 = tk.CTkButton(top, text="Open", fg_color = "#29213b", text_color = "#FFFFFF", hover_color = "#302940", command = OpenFile)
b1.pack(side=tk.LEFT, padx=2, pady=0)

lineCounter = tk.CTkTextbox(canvas, fg_color = "#14121a", text_color = "#FFFFFF", width=45, activate_scrollbars=False)
lineCounter.pack(side=tk.LEFT, fill = tk.Y)
lineCounter.tag_config("center", justify='center')

entry = tk.CTkTextbox(canvas, fg_color = "#201c29", text_color = "#FFFFFF", wrap="none", undo=True)
entry.pack(expand = True, fill = tk.BOTH)

# Standard Functionalities
entry.bind('<KeyPress>', KeyPress)
entry.configure(yscrollcommand=UpdateLineScroll)
consoleentry.bind("<KeyPress>", ConsoleExecute)

# Tags
entry.tag_config("orange", foreground="orange")
entry.tag_config("blue", foreground="#77BBFF")
entry.tag_config("green", foreground="#64f586")
entry.tag_config("grey", foreground="grey")
entry.tag_config("red", foreground="#f28749")

# Hotkeys
entry.bind("<Control-s>", SaveToFile)
entry.bind("<Control-d>", DeleteLine)
entry.bind("<Control-r>", ReplaceOcc)
entry.bind("<Control-g>", GoToLine)

suggestion = tk.CTkLabel(canvas, bg_color="#14121a", text_color = "#FFFFFF")

# Load File from ArgV

if len(sys.argv) >= 2:
	AddToArray(open(sys.argv[1]), None)

# Shell Start

threading.Thread(target=ConsoleReadOut, daemon = True).start()

# App Start

canvas.mainloop()
