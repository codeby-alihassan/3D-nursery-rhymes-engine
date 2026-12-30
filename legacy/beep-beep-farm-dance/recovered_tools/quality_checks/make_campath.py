# Recovered from the production log. Made scripts/bb/campath.npy: places near the camera where no flowers may grow.
# Run motion.py for parts 0-3 first; it writes mo_0.pkl to mo_3.pkl.
# WARNING: do not regenerate this file for the finished film. Later shot changes would move flowers and change approved frames.
import pickle,sys,numpy as np
R=[]; [R.extend(pickle.load(open(f'mo_{k}.pkl','rb'))) for k in range(4)]
C=np.array([r[4][:3,3] for r in R]); C=C[C[:,2]<1.8]; r=np.where(C[:,2]<.9,1.75,1.25)
P=np.unique(np.round(np.column_stack([C[:,:2],r])/.05)*.05,axis=0); np.save(sys.argv[1],P); print('camera path points',len(P))
