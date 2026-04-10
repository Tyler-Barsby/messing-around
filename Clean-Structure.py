import os

SOURCE_FILE_EXTENSIONS = {".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs"}

def get_target_folders(md_file):
    targets = []
    if not os.path.exists(md_file):
        return targets

    with open(md_file, 'r') as f:
        for line in f:
            clean_line = line.strip().lstrip('* ').lstrip('- ').strip()
            if clean_line and not clean_line.startswith('#'):
                targets.append(clean_line)
    return targets

def rename_target_files_to_hyphenated_title_case(md_config):
    target_folders = get_target_folders(md_config)

    for folder in target_folders:
        if os.path.isdir(folder):
            for root, dirs, files in os.walk(folder):
                if folder == ".":
                    dirs[:] = []
                for filename in files:
                    name, ext = os.path.splitext(filename)
                    if ext.lower() not in SOURCE_FILE_EXTENSIONS:
                        continue
                    old_path = os.path.join(root, filename)
                    new_name = name.title().replace(" ", "-") + ext
                    new_path = os.path.join(root, new_name)

                    if old_path != new_path:
                        try:
                            os.rename(old_path, new_path)
                        except OSError:
                            pass

if __name__ == "__main__":
    rename_target_files_to_hyphenated_title_case("folders.md")