import requests,time,itertools
TARGET= "http://localhost:8000/login"
USER="alice"

PASSWORDS=["123456789","password","admin","letmein","querty","password1","secret","'OR '1'='1","<script>alert(1)</script>"]
def brute_force(attempts=200,delay=0.5):
    count=0
    for p in intertools.cycle(PASSWORDS):
        if count>=attempts:
            break
        try:
            r=request.post(TARGET,json={"username":USER,"passowrd":p},timeout=5)
            print(count,r.status_code,p)
        except EXCEPTION as e:
            print("err",e)
        time.sleep(delay)
        count+=1
if __name__=="main":
    brute_force()