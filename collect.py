import json,re,html,time,sys,os,datetime,urllib.request
STORES={"Global Iraq":"https://globaliraq.iq","AL-NABAA":"https://store.alnabaa.com"}
# first match wins
RULES=[("Laptop Accessories",r"laptop (bag|stand|cooler|sleeve)|backpack|cooling pad"),
("Cables, Chargers & Adapters",r"charger|\bcable\b"),("Memory (RAM)",r"so-?dimm|laptop (ram|memory)"),
("Laptops",r"laptop|notebook|macbook"),("Gaming PCs",r"gaming pc"),("Desktop PCs",r"desktop pc|all[- ]in[- ]one"),
("Motherboards",r"motherboard|mainboard"),("Graphics Cards",r"graphics? card|geforce|radeon rx"),
("Thermal Paste & Pads",r"thermal (paste|pad|compound)|mx-\d"),("CPU Coolers",r"cooler|liquid cool|\baio\b"),
("Case Fans",r"\bfans?\b(?!.*(cooler|card))"),("Processors",r"processor|ryzen.? [3579] \d{4}|core.? i[3579][- ]\d{4}|core ultra [579]"),
("Monitors",r"monitor"),("Power Supplies",r"power supply|\bpsu\b|80 ?(\+|plus)"),("SSD",r"\bssd\b|nvme"),
("Hard Drives",r"\bhdd\b|hard (disk|drive)"),("Memory (RAM)",r"ddr[345]"),("PC Cases",r"\bcase\b|tower|chassis"),
("Keyboard + Mouse Combos",r"combo"),("Mouse Pads",r"mouse ?pad"),("Mice",r"\bmouse\b"),("Keyboards",r"keyboard"),
("Headsets & Earphones",r"headset|headphone|earphone|earbud"),("Speakers",r"speaker|soundbar"),
("Microphones",r"microphone"),("Webcams",r"webcam"),("Controllers & Wheels",r"controller|gamepad|racing wheel"),
("Routers, Mesh & Access Points",r"router|\bmesh\b|access point"),("Network Switches",r"switch.*port|port.*switch"),
("Network Cards & Adapters",r"wi-?fi.*adapter|network card"),("TVs",r"\btv\b|television"),
("Printers, Scanners & Ink",r"printer|scanner|toner|\bink\b"),("Gaming Chairs",r"chair"),
("Security Cameras & Smart Home",r"camera"),("UPS & Power",r"\bups\b"),("External Storage & Flash",r"flash drive|external|sd card")]
WORDS="shadow ventus gaming trio eagle windforce aorus prime dual tuf strix pulse nitro infinity gamingpro aero vanguard suprim expert ice white oc sff 2x 3x lightning triple".split()

def fetch(base):
    out=[]
    for page in range(1,101):
        req=urllib.request.Request(f"{base}/products.json?limit=250&page={page}",headers={"User-Agent":"IraqPCPrices/1.0 (price comparison)"})
        batch=json.load(urllib.request.urlopen(req,timeout=60))["products"]
        if not batch: break
        out+=batch; time.sleep(2)
    return out

def key(cat,brand,t):
    if cat=="Graphics Cards":
        chip=re.search(r"(rtx|rx|gt)\s?\d{3,4}(\s?ti)?(\s?super)?(\s?xt)?",t)
        mem=re.search(r"\b(2|4|6|8|10|12|16|20|24|32)\s?gb?\b",t)
        if chip: return (cat,brand,chip.group(0).replace(" ",""),mem and mem.group(1),tuple(w for w in WORDS if re.search(rf"\b{w}\b",t)))
    if cat=="Processors":
        m=re.search(r"\b(\d{4,5}[a-z0-9]{0,3}|ultra [579] \d{3}[a-z]*)\b",t)
        if m: return (cat,m.group(1),bool(re.search(r"\btr[ay]y?\b",t)))
    return (cat,brand,re.sub(r"[^a-z0-9]+","",t))

def main():
    items,failed={},[]
    for store,base in STORES.items():
        try: products=fetch(base)
        except Exception as e: print(store,"failed:",e); failed.append(store); continue
        print(store,len(products),"products")
        for p in products:
            if "hidden_from_website" in p.get("tags",[]): continue
            v=[x for x in p["variants"] if x.get("available") and float(x["price"])>0]
            if not v: continue
            v=min(v,key=lambda x:float(x["price"]))
            price=int(float(v["price"])); was=int(float(v.get("compare_at_price") or 0))
            title=p["title"]; low=re.sub("[™®]","",title.lower()); brand=p.get("vendor") or "Other"
            text=low+" "+(p.get("product_type") or "").lower()
            cat=next((c for c,r in RULES if re.search(r,text)),"Other")
            short=re.split(r" [–|,] ",re.sub(r"[™®]|GeForce |Graphics Card","",title))[0]
            short=re.sub("^"+re.escape(brand)+r"\s+","",short,flags=re.I).strip()[:80]
            it=items.setdefault(key(cat,brand.lower(),low),{"c":cat,"b":html.escape(brand),"n":html.escape(short),"p":{},"x":{},
                "t":("AMD" if re.search(r"radeon|\brx\b|ryzen|amd",low) else "NVIDIA" if cat=="Graphics Cards" else "Intel") if cat in("Graphics Cards","Processors") else "",
                "img":html.escape(p["images"][0]["src"]) if p.get("images") else ""})
            if store not in it["p"] or price<it["p"][store]:
                it["p"][store]=price
                it["x"][store]=[html.escape(title),p["handle"],was if was>price else 0]
    old=json.load(open("data.json",encoding="utf-8")) if os.path.exists("data.json") else None
    if not items or (failed and old): sys.exit("Stopped: a store could not be read")
    history={i["b"]+" "+i["n"]:i.get("h",[]) for i in (old or {}).get("items",[])}
    now=datetime.datetime.utcnow()+datetime.timedelta(hours=3)
    out,x=[],{}
    for it in items.values():
        name=base_name=it["b"]+" "+it["n"]; k=2
        while name in x: name=f"{base_name} ({k})"; k+=1
        it["n"]=name[len(it["b"])+1:]
        x[name]=it.pop("x")
        it["p"]=sorted(it["p"].items(),key=lambda a:a[1])
        h=history.get(name,[]); best=it["p"][0][1]
        if not h or h[-1][1]!=best: h=h+[[now.strftime("%Y-%m-%d"),best]]
        it["h"]=h[-200:]; out.append(it)
    out.sort(key=lambda i:-len(i["p"]))
    json.dump({"updated":now.strftime("%Y-%m-%d %H:%M"),"items":out,"x":x},open("data.json","w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
    print(len(out),"items,",sum(len(i["p"])>1 for i in out),"in both stores")

if __name__=="__main__": main()
