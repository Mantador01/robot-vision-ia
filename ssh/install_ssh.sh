#!/bin/bash



printf "\nCreate .ssh directory... \n"
# Create the .ssh directory if it doesn't exist
mkdir -p ~/.ssh

printf "\nRaspberry setup \n"

printf "\nCreate Key \n"

ssh-keygen -f ~/.ssh/pi 

# Add the SSH key to the authorized_keys file


printf "\nAdd key to raspberry \n"

ssh-copy-id -i ~/.ssh/pi.pub robinator@10.42.0.1


printf "\nRobot1 setup \n"

printf "\nCreate Key \n"

ssh-keygen -f ~/.ssh/robot1

# Add the SSH key to the authorized_keys file


printf "\nAdd key to robot1 \n"

ssh-copy-id -i ~/.ssh/robot1.pub robot@10.42.0.42


printf "\nRobot2 setup \n"

printf "\nCreate Key \n"

ssh-keygen -f ~/.ssh/robot2

# Add the SSH key to the authorized_keys file


printf "\nAdd key to robot2 \n"

ssh-copy-id -i ~/.ssh/robot2.pub robot@10.42.0.69



