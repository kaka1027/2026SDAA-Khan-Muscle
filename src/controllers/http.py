"""HTTP controller: protocol, authentication, input limits and error mapping."""
import csv
import io
import json
import logging
import secrets
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from models.coach import read_guide
from models.platform import DomainError, require


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 256

    def __init__(self, address, model, demo=False):
        super().__init__(address, Controller)
        self.model = model
        self.demo = demo


class Controller(BaseHTTPRequestHandler):
    server_version = 'TrailTogether/1.0'

    def log_message(self, format, *args):
        # Never log credentials, query strings, request bodies or session cookies.
        logging.info('%s %s', self.command, urlparse(self.path).path)

    def reply(self, value, status=200, content_type='application/json; charset=utf-8', cookie=None):
        body = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        # model-viewer's shadow DOM template contains a fixed stylesheet.
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'sha256-PXtZZkJMMyc18o/DN1ZEFOJ2qEGq95IQbVaJFMOXOb0='; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if cookie:
            self.send_header('Set-Cookie', cookie)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)

    def dispatch(self, post):
        request=secrets.token_hex(8)
        user=None
        data={}
        try:
            path=urlparse(self.path).path
            if not post and path in ('/','/app.js','/i18n.js','/theme.js','/style.css','/trip-map.js','/khan-avatar.js','/vendor/gsap.min.js',
                    '/vendor/model-viewer.min.js','/vendor/model-viewer.LICENSE.txt','/media/khan.glb','/media/khan-poster.webp',
                    '/media/khan-run-sheet.webp',
                    '/vendor/maplibre-gl-csp.js','/vendor/maplibre-gl-csp-worker.js','/vendor/maplibre-gl.css',
                    '/vendor/maplibre-gl.LICENSE.txt','/media/guangzhou-map.geojson',
                    '/vendor/ScrollTrigger.min.js','/vendor/Flip.min.js','/vendor/chart.umd.min.js',
                    '/vendor/chart.LICENSE.txt','/media/guide-hiking.webp',
                    '/media/guide-walking.webp','/media/guide-strength.webp','/media/guide-core.webp',
                    '/media/activity-baiyun.webp','/media/activity-central-lake.webp','/media/activity-huolu.webp',
                    '/media/equipment-poles-light.webp','/media/equipment-poles-carbon.webp','/media/equipment-backpack.webp',
                    '/media/equipment-headlamp.webp','/media/equipment-dumbbell.webp','/media/equipment-mat.webp','/media/equipment-band.webp'):
                name='index.html' if path=='/' else path[1:]
                content_type={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8',
                              '.js':'text/javascript; charset=utf-8','.webp':'image/webp','.glb':'model/gltf-binary',
                              '.geojson':'application/geo+json','.txt':'text/plain; charset=utf-8'}[Path(name).suffix]
                return self.reply((Path(__file__).resolve().parents[1]/'views'/name).read_bytes(),content_type=content_type)
            if post:
                # Custom JSON content type/header plus no CORS support blocks cross-site forms.
                require(self.headers.get('Content-Type','').split(';')[0]=='application/json' and self.headers.get('X-Requested-With')=='TrailTogether','请求格式或CSRF检查失败','FORBIDDEN',403)
                length=int(self.headers.get('Content-Length','0'))
                max_body = 22*1024*1024 if path.rsplit('/',1)[-1] in ('appeal','request_cancellation','report_damage','add_evidence','return') else 65536
                require(0<length<=max_body,'请求体超过允许大小','INVALID',413)
                data=json.loads(self.rfile.read(length))
                require(isinstance(data,dict),'请求须为JSON对象')
            model=self.server.model
            if post and path in ('/api/login','/api/signup','/api/reset-request','/api/reset','/api/verify-contact'):
                if path=='/api/login':
                    result=model.login(data,self.client_address[0])
                    secure='; Secure' if not self.server.demo else ''
                    return self.reply({'data':{'name':result['name']},'request_id':request},cookie='session='+result['token']+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200'+secure)
                if path=='/api/signup': result=model.signup(data)
                elif path in ('/api/reset-request','/api/verify-contact'):
                    purpose='reset' if path=='/api/reset-request' else 'signup'
                    result=model.issue_code(data,self.client_address[0],self.server.demo,purpose)
                else: result=model.reset(data)
                return self.reply({'data':result,'request_id':request})
            cookies=SimpleCookie(self.headers.get('Cookie',''))
            token=cookies['session'].value if 'session' in cookies else ''
            user=model.authenticate(token)
            if post and path=='/api/logout':
                model.logout(token)
                return self.reply({'data':{'message':'已退出'},'request_id':request},cookie='session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
            query={k:v[0] for k,v in parse_qs(urlparse(self.path).query).items()}
            if not post and path=='/api/guide': result=read_guide(model,user,query)
            elif post and path=='/api/contact': result=model.contact(user,data.get('id'),data.get('reason'),request,data.get('reservation_id'))
            elif post and path=='/api/contact-code': result=model.issue_code(data,self.client_address[0],self.server.demo,'contact',user)
            elif post and path=='/api/update-contact': result=model.update_contact(user,data,request)
            elif not post and path=='/api/state': result=model.snapshot(user,query)
            elif not post and path=='/api/my-equipment': result=model.my_equipment(user,query)
            elif not post and path=='/api/operation': result=model.operation(user,query.get('id'))
            elif not post and path=='/api/evidence':
                content, mime = model.evidence_file(user,query.get('id'),request)
                return self.reply(content,content_type=mime)
            elif not post and path=='/api/activity': result=model.activity_detail(user,query.get('id'))
            elif not post and path=='/api/availability': result=model.availability(user,query)
            elif not post and path=='/api/audit': result=model.audits(user,query)
            elif not post and path=='/api/statistics': result=model.statistics(user,query.get('start'),query.get('end'))
            elif not post and path=='/api/roster':
                rows=model.roster(user,query.get('id'),request)
                stream=io.StringIO(); writer=csv.writer(stream)
                english=query.get('lang')=='en'
                writer.writerow(['Name','Masked contact','Status'] if english else ['姓名','脱敏联系方式','状态'])
                for record in rows:
                    if english: record[2]={'registered':'Registered','checked_in':'Checked in','completed':'Completed'}.get(record[2],record[2])
                    writer.writerow(["'"+value if isinstance(value,str) and value.startswith(('=','+','-','@','\t','\r','\n')) else value for value in record])
                return self.reply(('\ufeff'+stream.getvalue()).encode('utf-8'),content_type='text/csv; charset=utf-8')
            elif post and path.startswith('/api/commands/'):
                result=model.command(user,path.rsplit('/',1)[-1],data,request)
            else: raise DomainError('NOT_FOUND','接口不存在',404)
            self.reply({'data':result,'request_id':request})
        except DomainError as error:
            if post or urlparse(self.path).path in ('/api/roster','/api/audit','/api/statistics'):
                try: self.server.model.failed_operation(user,urlparse(self.path).path,error.code,request,data if isinstance(data,dict) else None)
                except Exception: logging.exception('Failure audit could not be persisted: %s',request)
            self.reply({'error':{'code':error.code,'message':error.message},'request_id':request},error.status)
        except (ValueError, TypeError, KeyError, OverflowError):
            self.reply({'error':{'code':'INVALID','message':'参数格式有误，请检查输入'},'request_id':request},400)
        except Exception:
            logging.exception('Request %s failed',request)
            self.reply({'error':{'code':'INTERNAL','message':'服务暂时异常，请凭请求编号联系管理员'},'request_id':request},500)
