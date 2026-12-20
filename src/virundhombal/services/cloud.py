"""Private cookbook. Identity comes exclusively from API Gateway JWT context."""
import json
import os
from datetime import datetime, timezone
from uuid import uuid4
from .recipes import Problem, summary
from ..contracts import encode


def table():
    name = os.getenv('RECIPES_TABLE_NAME')
    if not name:
        raise Problem(503, 'CLOUD_DISABLED', 'Cloud cookbook is not configured')
    import boto3
    return boto3.resource('dynamodb').Table(name)


def handle(method, path, payload, identity):
    if not isinstance(identity, str) or not identity:
        raise Problem(401, 'UNAUTHENTICATED', 'Sign in to access your cookbook')
    key = path.split('/')[-1] if path.count('/') == 2 else None
    if method not in (('GET', 'PUT', 'DELETE') if key else ('GET', 'POST')):
        raise Problem(405, 'METHOD_NOT_ALLOWED', 'Unsupported method')
    db = table()
    if key and (len(key) > 64 or not key.isascii()):
        raise Problem(404, 'NOT_FOUND', 'Recipe not found')
    if method == 'GET' and not key:
        from boto3.dynamodb.conditions import Key
        args = {'KeyConditionExpression': Key('user_id').eq(identity)}
        result = []
        while True:
            page = db.query(**args)
            result.extend(json.loads(x['entry']) for x in page['Items'])
            if not page.get('LastEvaluatedKey'):
                return result
            args['ExclusiveStartKey'] = page['LastEvaluatedKey']
    if method == 'POST' and not key:
        key = str(uuid4())
    if not key:
        raise Problem(405, 'METHOD_NOT_ALLOWED', 'Unsupported method')
    pk = {'user_id': identity, 'recipe_id': key}
    if method == 'GET':
        item = db.get_item(Key=pk).get('Item')
        if not item:
            raise Problem(404, 'NOT_FOUND', 'Recipe not found')
        return json.loads(item['entry'])
    if method == 'DELETE':
        if not db.get_item(Key=pk, ConsistentRead=True).get('Item'):
            raise Problem(404, 'NOT_FOUND', 'Recipe not found')
        db.delete_item(Key=pk)
        return {'deleted': True}
    if method not in ('POST', 'PUT'):
        raise Problem(405, 'METHOD_NOT_ALLOWED', 'Unsupported method')
    raw = payload.get('recipe')
    if not isinstance(raw, dict):
        raise Problem(422, 'INVALID_INPUT', 'Recipe required')
    recipe = encode(summary(raw)['recipe'])
    # Preserve recipe step references; storage identifier is separate.
    entry = {'cloud_id': key, 'personal': True, 'recipe': recipe,
             **{k: str(payload.get(k, ''))[:400] for k in ('description', 'illustration', 'tamil')}}
    stamp = datetime.now(timezone.utc).isoformat()
    item = {**pk, 'entry': json.dumps(entry, ensure_ascii=False), 'updated_at': stamp}
    if len(item['entry'].encode()) > 350000:
        raise Problem(413, 'TOO_LARGE', 'Recipe exceeds cloud storage limit')
    if method == 'PUT':
        if not db.get_item(Key=pk).get('Item'):
            raise Problem(404, 'NOT_FOUND', 'Recipe not found')
        db.put_item(Item=item, ConditionExpression='attribute_exists(recipe_id)')
    else:
        db.put_item(Item=item, ConditionExpression='attribute_not_exists(recipe_id)')
    return entry
