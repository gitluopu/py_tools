import numpy as np
import sys
d = np.load(sys.argv[1], allow_pickle='TRUE').item()
print(d)



d = np.load(sys.argv[1], allow_pickle='TRUE').item()
print(d)
print("/n*****************/n")
d.clear()
np.save(sys.argv[1], d)
d = np.load(sys.argv[1], allow_pickle='TRUE').item()
print(d)