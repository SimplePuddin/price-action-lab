import learning
train=[dict(v=[x%2],y=x%2,t=x,end=x*1000+1) for x in range(120)]
fit=learning.fit(train,.03)
check(learning.predict(train[1],fit)>.8 and learning.predict(train[0],fit)<.2,'logistic direction')
train[59]['end']=60000
check(list(map(len,learning.split(train,60,90)))==[59,30,30],'crossing label purged')
check(r['model']['confidence']==None and r['model']['use']=='Kurallar','no unqualified percent or activation')
