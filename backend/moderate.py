"""Local moderation CLI. Token is read from environment, never arguments."""
import argparse,json,os,urllib.request
def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["list","approve","reject"])
    p.add_argument("id",nargs="?")
    a=p.parse_args()
    token=os.environ.get("GRATIPHI_ADMIN_TOKEN")
    if not token: p.error("Set GRATIPHI_ADMIN_TOKEN")
    data=None
    if a.action!="list":
        if not a.id: p.error("Entry ID required")
        data=json.dumps({"id":a.id,"status":"approved" if a.action=="approve" else "rejected"}).encode()
    req=urllib.request.Request("http://127.0.0.1:"+str(int(os.environ.get("PORT","8000")))+"/moderation",data=data,headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=10) as r:
        print(json.dumps(json.load(r),indent=2,ensure_ascii=True))
if __name__=="__main__": main()
