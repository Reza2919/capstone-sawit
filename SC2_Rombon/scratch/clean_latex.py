import os
import re

filepath = r'c:\Users\yusti\.gemini\antigravity-ide\scratch\drone_project\PROPOSAL_CAPSTONE.md'
with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace patterns like $1.5 - 3\text{ meter}$ with 1.5 - 3 meter
new_content = re.sub(r'\$([0-9\.\- <>=]+)\\text\{\s*(.*?)\}\$', r'\1 \2', content)

# Replace remaining patterns like $< 4\text{ ha}$ if missed
new_content = re.sub(r'\$< (.*?)\\text\{\s*(.*?)\}\$', r'< \1 \2', new_content)
new_content = re.sub(r'\$\ge (.*?)\\text\{\s*(.*?)\}\$', r'>= \1 \2', new_content)
new_content = re.sub(r'\$([0-9]+)\^\circ\$', r'\1°', new_content)

if new_content != content:
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print('Fixed LaTeX formatting.')
