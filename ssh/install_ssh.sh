#!/bin/bash

echo "Installing SSH key..."

# Create the .ssh directory if it doesn't exist
mkdir -p ~/.ssh


echo "create key"
# Copy the SSH key to the .ssh directory

ssh-keygen -f ~/.ssh/pi 

# Add the SSH key to the authorized_keys file

echo "add key to raspberry"

ssh-copy-id -i ~/.ssh/pi.pub robinator@10.42.0.1

