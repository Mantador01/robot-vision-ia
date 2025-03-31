import os
import re
from turtledemo.sorting_animate import init_shelf


def get_ip_from_name(name):
    if name == "pi":
        return "10.42.0.1"
    elif name == "robot1":
        return "10.42.0.42"
    elif name == "robot2":
        return "10.42.0.69"

    #error
    print("Error: no ip found for name ", name)

def get_username_from_name(name):
    if name == "pi":
        return "robinator"
    elif name == "robot1":
        return "robot"
    elif name == "robot2":
        return "robot"

    #error
    print("Error: no username found for name ", name)

folders = [f for f in os.listdir() if os.path.isdir(f) and f[0] != '.' and f != "deploiment"]
#print(folders)
for folder in folders:
    deploy_files = [f for f in os.listdir(folder) if os.path.isfile(folder+'/'+f) and re.findall(".cfg$", f)]
    for file in deploy_files:
        f = open(folder + '/' + file)

        dist = ""
        name = ""
        ip = ""
        init_cmd = ""
        run_cmd = ""


        for line in f:
            if re.search("target", line):
                dist = line.split()[-1]
                name = get_username_from_name(dist)
                ip = get_ip_from_name(dist)
                print(dist)
                break

        for line in f:
            if re.search("init_cmd", line):
                init_cmd = line.split('=')[-1].lstrip().rstrip()
                break

        for line in f:
            if re.search("run_cmd", line):
                init_cmd = line.split('=')[-1].lstrip().rstrip()
                break

        ssh_cmd = ""
        if (dist != "local"):
            print("scp -i ~/.ssh/" + dist + " -r " + folder + " " + get_username_from_name(dist) + "@" + get_ip_from_name(dist) + ":~/" + folder)
            exec("scp -i ~/.ssh/" + dist + " -r " + folder + " " + get_username_from_name(dist) + "@" + get_ip_from_name(dist) + ":~/" + folder)

            ssh_cmd = "ssh -i ~/.ssh/" + dist + " " + get_username_from_name(dist) + "@" + get_ip_from_name(dist)

        # run init cmd


        if (init_cmd != ""):

            print(ssh_cmd + " '" + init_cmd + "'")
            exec (ssh_cmd + " '" + init_cmd + "'")

        if (run_cmd != ""):
            print(ssh_cmd + " '" + run_cmd + "'" + " > " + folder + "/log.txt 2>&1 &")
            exec(ssh_cmd + " '" + run_cmd + "'" + " > " + folder + "/log.txt 2>&1 &")

    # print(f.read())






