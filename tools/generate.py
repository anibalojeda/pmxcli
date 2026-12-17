import json,re,collections
s=open('apidoc.js').read()
schema=json.JSONDecoder().raw_decode(s[s.index('['):])[0]
ops={}
def walk(nodes):
 for n in nodes:
  for m,o in n.get('info',{}).items():
   ops[m+' '+n['path']]=o
  walk(n.get('children',[]))
walk(schema)
catalog={}
for route,o in ops.items():
 method,path=route.split()
 name=method.lower()+'-'+re.sub(r'{([^}]+)}',r'by-\1',path.strip('/')).replace('/','-').replace('_','-')
 for kind,label in [('qemu','vm'),('lxc','ct')]:
  base='/nodes/{node}/'+kind
  if path==base:name=label+('-list' if method=='GET' else '-create')
  if path==base+'/{vmid}':name=label+('-delete' if method=='DELETE' else '-info')
  if path==base+'/{vmid}/config' and method=='GET':name=label+'-config'
  if path==base+'/{vmid}/status/current':name=label+'-status'
  if path.startswith(base+'/{vmid}/status/') and method=='POST':name=label+'-'+path.split('/')[-1]
 assert name not in catalog,name
 params={k:{f:v[f] for f in ('optional','description','type','enum','default','typetext') if f in v} for k,v in o['parameters'].get('properties',{}).items()}
 for field in re.findall(r'{([^}]+)}',path):params.setdefault(field,{}).pop('optional',None)
 catalog[name]=[method,path,o.get('description',''),o['allowtoken'],params]
print(len(catalog),[k for k in catalog if k.startswith('vm-')])
with open('pve-api.json','w') as out:json.dump(catalog,out,sort_keys=True,indent=1)
