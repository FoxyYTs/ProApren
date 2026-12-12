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
