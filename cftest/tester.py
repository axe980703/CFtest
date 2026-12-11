import os, sys, glob, subprocess, time, configparser
from cftest import server


CONFIG_PATH = os.path.expanduser("~/.config/cftest/config.ini")


def load_from_cfg(key, default=None):
    config = configparser.ConfigParser()
    config.read(CONFIG_PATH)
    return config.get("cftest", key, fallback=default)


def set_to_cfg(key, value):
    config = configparser.ConfigParser()
    config.read(CONFIG_PATH)
    if not config.has_section("cftest"):
        config.add_section("cftest")
    config.set("cftest", key, str(value))
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        config.write(f)


def compile_source(path):
    exe = os.path.splitext(path)[0]
    res = subprocess.run(["g++", "-O2", "-static", "-std=c++20", "-o", exe, path], capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit("Compilation failed:\n" + res.stderr)
    return exe


def test_solution(sol_path):
    mode = load_from_cfg("mode", "compilerun")
    if mode == "compilerun":    
        sol_path = compile_source(sol_path)
    elif mode == "justrun":
        sol_path = os.path.splitext(sol_path)[0]

    smpl_dir = server.get_samples_dir()
    smpl_n = len(os.listdir(smpl_dir)) // 2
    
    for i in range(1, smpl_n + 1):
        if smpl_n > 1:
            print(f"TEST SAMPLE #{i}")
        test_sample(i, sol_path)


def test_sample(smpl_n, sol_path):
    smpl_dir = server.get_samples_dir() 
    inp_path = os.path.join(smpl_dir, f"sample{smpl_n}.in")
    out_path = os.path.join(smpl_dir, f"sample{smpl_n}.out")
    
    with open(inp_path) as inp_file:
        result = subprocess.run(
            [sol_path],
            stdin=inp_file,
            capture_output=True,
            text=True,
            timeout=4
        )    

    got_output = result.stdout
    with open(out_path, "r") as out_file:
        correct_output = out_file.read()
    
    check_outputs(got_output, correct_output)


def check_outputs(got_out, cor_out):
    got_rows, cor_rows = got_out.split("\n"), cor_out.split("\n")

    dif = abs(len(got_rows) - len(cor_rows))
    if len(got_rows) < len(cor_rows):
        got_rows += [""] * dif
    if len(cor_rows) < len(got_rows):
        cor_rows += [""] * dif

    for i, (got_row, cor_row) in enumerate(zip(got_rows, cor_rows), start=1):
        g_row, c_row = got_row.strip(), cor_row.strip()
        ok = (g_row == c_row)
        color = ["\033[91m", "\033[92m"][int(ok)]
        msg = ('' if ok else f'  (expected: "{c_row}")')
        print(color + g_row, msg)
    
    print("\033[0m")


def refine_path(path):
    return os.path.abspath(os.path.expanduser(path))     


def is_regular_call():
    return len(sys.argv) == 1


def is_regular_call_including_path():
    return len(sys.argv) == 2 and sys.argv[1].endswith(".cpp")


def is_setpath_call():
    return len(sys.argv) == 3 and sys.argv[1] == "setpath"


def is_setargs_call():
    return len(sys.argv) >= 3 and sys.argv[1] == "setargs"


def is_setmode_call():
    return len(sys.argv) == 3 and sys.argv[1] == "setmode"


def is_help_call():
    return len(sys.argv) == 2 and sys.argv[1] == "help"


def resolve_regular(source_path):
    if not source_path:
        files = sorted(glob.glob("*.cpp"))
        if not files:
            sys.exit("No .cpp files found in current directory, specify path using: cftest setpath")
        source_path = refine_path(files[0]) 
    return source_path


def resolve_regular_including_path():
    return refine_path(sys.argv[1])


def resolve_setpath():
    path = refine_path(sys.argv[2])
    set_to_cfg("solution_path", path)


def resolve_setmode():
    mode = sys.argv[2]
    if mode != "justrun" and mode != "compilerun":
        sys.exit('Wrong mode, you can use "justrun" or "compilerun" modes only')
    set_to_cfg("mode", mode)


def resolve_setargs():
    pass 


def main():

    source_path = load_from_cfg("solution_path") 

    if is_regular_call():
        source_path = resolve_regular(source_path)
    elif is_regular_call_including_path():
        source_path = resolve_regular_including_path() 
    elif is_setpath_call():
        resolve_setpath() 
        return
    elif is_setargs_call():
        pass    
        return
    elif is_setmode_call():
        resolve_setmode() 
        return
    elif is_help_call():
        pass
        return
    else:
        print("Unknown command, you can see supported ones by typing: cftest help")
        return

    server.ensure_server_running()
    
    if not server.wait_for_samples(timeout=5):
        print("Cannot grab samples, check if a codeforces tab is opened")
        return

    test_solution(source_path) 


if __name__ == "__main__":
    main()
