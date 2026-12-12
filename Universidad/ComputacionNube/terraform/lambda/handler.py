import json
from datetime import datetime, timezone
from urllib.parse import unquote_plus

import boto3

s3 = boto3.client("s3")


def lambda_handler(event, context):
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        # S3 entrega la key URL-encoded (espacios como "+")
        key = unquote_plus(record["s3"]["object"]["key"])
        nombre = key.removeprefix("uploads/")
        mensaje = f"Archivo subido: {nombre}"
        print(mensaje)

        # Deja constancia de lo impreso para que la web lo muestre (registros/ no dispara la Lambda)
        s3.put_object(
            Bucket=bucket,
            Key=f"registros/{nombre}.json",
            ContentType="application/json",
            Body=json.dumps({
                "key": key,
                "nombre": nombre,
                "bytes": record["s3"]["object"].get("size", 0),
                "mensaje": mensaje,
                "procesado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "request_id": context.aws_request_id,
            }),
        )
