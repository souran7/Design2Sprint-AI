import os
import argparse
from pathlib import Path

# Directories and files to exclude from the context
IGNORE_DIRS = {
    '.git', '.venv', 'venv', 'env', '__pycache__', 'node_modules', 
    'build', 'dist', '.idea', '.vscode', 'coverage', '.pytest_cache'
}

# File extensions to exclude (mostly binaries, media, and compiled files)
IGNORE_EXTS = {
    '.pyc', '.pyo', '.pyd', '.so', '.dll', '.class', '.exe', 
    '.png', '.jpg', '.jpeg', '.gif', '.ico', '.pdf', '.zip', 
    '.tar', '.gz', '.mp4', '.mp3', '.wav', '.sqlite3', '.db'
}

# Specific files to ignore
IGNORE_FILES = {
    'project_context.txt', 'project_context.py', '.DS_Store', 'package-lock.json', 'poetry.lock'
}

def generate_tree(root_path: Path) -> str:
    """Generates a text representation of the directory structure."""
    tree_str = []
    for root, dirs, files in os.walk(root_path):
        # Modify dirs in-place to skip ignored directories
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        
        level = str(Path(root).relative_to(root_path)).count(os.sep)
        if str(Path(root)) == str(root_path):
            level = 0
            
        indent = ' ' * 4 * level
        folder_name = os.path.basename(root)
        if folder_name:
            tree_str.append(f"{indent}{folder_name}/")
            
        subindent = ' ' * 4 * (level + 1)
        for f in sorted(files):
            if f not in IGNORE_FILES and Path(f).suffix.lower() not in IGNORE_EXTS:
                tree_str.append(f"{subindent}{f}")
                
    return '\n'.join(tree_str)

def generate_context(root_dir='.', output_file='project_context.txt'):
    """Reads directory structure and file contents into a single output file."""
    root_path = Path(root_dir).resolve()
    output_path = Path(output_file)
    
    print(f"Gathering project context from: {root_path}")
    
    with open(output_path, 'w', encoding='utf-8') as out:
        out.write(f"# Project Context: {root_path.name}\n\n")
        
        # 1. Write Directory Structure
        out.write("## Directory Structure\n```text\n")
        out.write(generate_tree(root_path))
        out.write("\n```\n\n")
        
        # 2. Write File Contents
        out.write("## File Contents\n")
        for root, dirs, files in os.walk(root_path):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
            
            for file in sorted(files):
                file_path = Path(root) / file
                
                # Skip ignored files and extensions
                if file in IGNORE_FILES or file_path.suffix.lower() in IGNORE_EXTS:
                    continue
                
                # Skip the output file itself
                if file_path.resolve() == output_path.resolve():
                    continue
                
                relative_path = file_path.relative_to(root_path)
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Try to determine language for syntax highlighting
                    ext = file_path.suffix.lstrip('.')
                    lang = ext if ext else 'text'
                    
                    out.write(f"\n### `{relative_path}`\n")
                    out.write(f"```{lang}\n")
                    out.write(content)
                    out.write("\n```\n")
                except UnicodeDecodeError:
                    # Catch files that are actually binary but don't have a known extension
                    out.write(f"\n### `{relative_path}`\n")
                    out.write("*(Skipped: Binary or unsupported encoding)*\n")
                except Exception as e:
                    out.write(f"\n### `{relative_path}`\n")
                    out.write(f"*(Error reading file: {e})*\n")
                    
    print(f"Context successfully saved to: {output_path.absolute()}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a single-file context of your project.")
    parser.add_argument("-d", "--dir", default=".", help="Target directory (default: current directory)")
    parser.add_argument("-o", "--out", default="project_context.txt", help="Output file name (default: project_context.txt)")
    
    args = parser.parse_args()
    generate_context(args.dir, args.out)