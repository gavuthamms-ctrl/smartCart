import glob

ids = [
    "86787d21e6a4414694d560f6eb10c01e",
    "c6199a29792440e883c5010c06c7a4f0",
    "0d49d558ec9f4a61ac2c164d7b282ed7",
    "de3249cfca99461d9e1e75cfb613e1d5"
]

for filename in glob.glob("*.html"):
    with open(filename, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    for screen_id in ids:
        count = content.count(screen_id)
        if count > 0:
            print(f"File {filename} contains screen ID {screen_id} {count} times")
