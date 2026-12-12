#!/bin/bash
# User Data — EC2 con XAMPP + página "Hola Mundo"
# AMI: Amazon Linux 2 / Amazon Linux 2023
# Instancia: t3.micro

yum update -y
yum install -y wget perl

cd /tmp
wget -O xampp-installer.run \
  "https://sourceforge.net/projects/xampp/files/XAMPP%20Linux/8.2.12/xampp-linux-x64-8.2.12-0-installer.run/download"

chmod +x xampp-installer.run
./xampp-installer.run --mode unattended --unattendedmodeui none

/opt/lampp/lampp start

cat > /opt/lampp/htdocs/index.html << 'EOF'
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Hola Mundo</title>
</head>
<body>
    <h1>Hola Mundo</h1>
</body>
</html>
EOF

echo "/opt/lampp/lampp start" >> /etc/rc.d/rc.local
chmod +x /etc/rc.d/rc.local
