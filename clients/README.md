installed requests
with `pip install requests`

scp -r client/ robot@10.42.0.[42/69]:client/

si besoin
scp config.json robot@10.42.0.[42/69]:client/

(pense à mettre le bon robot_id dans la config)
mdp: maker


"api_url": "http://10.42.0.218:8080",


the cpp version:

requires IXWebSocket
to install:
go in a folder that won't cause a problem (like download), then:

git clone https://github.com/machinezone/IXWebSocket.git
cd IXWebSocket
mkdir build && cd build
cmake .. -DCMAKE_INSTALL_PREFIX=/usr/local
make -j$(nproc)
sudo make install


for the motors:

ev3dev-lang-cpp
https://github.com/ddemidov/ev3dev-lang-cpp