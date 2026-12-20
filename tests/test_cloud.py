import json
from virundhombal.api.router import route
from virundhombal.api.lambda_handler import handler


def test_private_requires_gateway_identity():
    status, _, _ = route('GET', '/api/v1/me/recipes', {'Authorization':'Bearer fake', 'X-User-Id':'victim'})
    assert status == 401


def test_id_token_not_accepted():
    event = {'version':'2.0','rawPath':'/api/v1/me/recipes','requestContext':{'http':{'method':'GET'},'authorizer':{'jwt':{'claims':{'sub':'a','token_use':'id'}}}}}
    assert handler(event)['statusCode'] == 401


def test_guest_health():
    status, _, body = route('GET','/api/v1/health')
    assert status == 200 and json.loads(body)['success']


def test_private_partition_isolation(monkeypatch):
    from virundhombal.services import cloud
    from virundhombal.services.recipes import Problem
    import pytest
    class FakeTable:
        def __init__(self):
            self.items = {('alice','r'): {'entry': '{"private": true}'}}
        def get_item(self, Key, **kwargs):
            item = self.items.get((Key['user_id'], Key['recipe_id']))
            return {'Item': item} if item else {}
        def delete_item(self, Key):
            del self.items[(Key['user_id'], Key['recipe_id'])]
    db = FakeTable()
    monkeypatch.setattr(cloud, 'table', lambda: db)
    assert cloud.handle('GET','me/recipes/r',{},'alice') == {'private': True}
    for method in ('GET','DELETE'):
        with pytest.raises(Problem):
            cloud.handle(method,'me/recipes/r',{'user_id':'alice'},'bob')
    assert ('alice','r') in db.items
    assert cloud.handle('DELETE','me/recipes/r',{},'alice') == {'deleted':True}
