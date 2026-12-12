#!/bin/bash
# User Data — EC2 con Flask API que lista instancias EC2
# AMI: Amazon Linux 2023 (ami-0db1c5c6dc64eb019)
# Instancia: t3.micro
# Requiere: IAM Instance Profile con permisos EC2 (rol-para-instancias-ec2)

dnf update -y
dnf install -y python3 python3-pip

pip3 install flask boto3

mkdir -p /opt/jadg-flask-api

cat > /opt/jadg-flask-api/app.py << 'PYEOF'
from flask import Flask
import boto3

app = Flask(__name__)

@app.route('/')
def list_instances():
    ec2 = boto3.client('ec2', region_name='us-east-1')
    response = ec2.describe_instances()

    instances = []
    for reservation in response['Reservations']:
        for instance in reservation['Instances']:
            instances.append({
                'id': instance['InstanceId'],
                'state': instance['State']['Name'],
                'type': instance['InstanceType'],
                'ip': instance.get('PublicIpAddress', 'N/A'),
                'key': instance.get('KeyName', 'N/A'),
                'launch': instance['LaunchTime'].strftime('%Y-%m-%d %H:%M UTC')
            })

    rows = ''.join(f"""
        <tr>
            <td>{i['id']}</td>
            <td>{i['state']}</td>
            <td>{i['type']}</td>
            <td>{i['ip']}</td>
            <td>{i['key']}</td>
            <td>{i['launch']}</td>
        </tr>""" for i in instances)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>EC2 Instances</title>
</head>
<body>
    <h1>Instancias EC2 ({len(instances)} encontradas)</h1>
    <table border="1" cellpadding="6" cellspacing="0">
        <thead>
            <tr>
                <th>Instance ID</th><th>Estado</th><th>Tipo</th>
                <th>IP Pública</th><th>Key Pair</th><th>Lanzamiento</th>
            </tr>
        </thead>
        <tbody>{rows}</tbody>
    </table>
</body>
</html>"""

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
PYEOF

# Registrar como servicio systemd para que arranque al reiniciar
cat > /etc/systemd/system/jadg-flask-api.service << 'EOF'
[Unit]
Description=JADG Flask EC2 API
After=network.target

[Service]
ExecStart=/usr/bin/python3 /opt/jadg-flask-api/app.py
Restart=always
User=root

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable jadg-flask-api
systemctl start jadg-flask-api
