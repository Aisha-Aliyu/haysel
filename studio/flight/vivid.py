"""Wakes the picture from the air up: more light in the shade, more colour in grass and sky, crisper detail."""
import cv2, numpy as np, sys
def vivid(im,gamma=.88,contrast=.16,vib=.34,warm=.012,sharp=.55,rad=2.2):
    x=im.astype(np.float32)/255; lab=cv2.cvtColor(x,cv2.COLOR_BGR2LAB); L=lab[...,0]/100
    base=cv2.GaussianBlur(L,(0,0),60); L=np.clip(L,0,1)**(gamma+.12*np.clip(base-.35,-.3,.4)); L=L+contrast*(L-.5)*(1-np.abs(2*L-1))*1.6; L=L+sharp*(L-cv2.GaussianBlur(L,(0,0),rad)); lab[...,0]=np.clip(L,0,1)*100
    c=np.hypot(lab[...,1],lab[...,2]); g=1+vib*np.exp(-(c/46)**2)+.05; lab[...,1]*=g; lab[...,2]*=g; lab[...,2]+=warm*100*L*.6
    grey=np.exp(-(c/13)**2)*np.clip((L-.12)/.2,0,1)*np.clip((.80-L)/.15,0,1); h,w=L.shape; low=np.clip((np.arange(h,dtype=np.float32)[:,None]/h-.30)/.08,0,1); k=grey*low; lab[...,2]+=k*(5.5-lab[...,2]*.5); lab[...,1]-=k*(lab[...,1]*.6)   # the track is stone, not lilac
    return (cv2.cvtColor(lab,cv2.COLOR_LAB2BGR).clip(0,1)*255).round().astype(np.uint8)
if __name__=='__main__':
    im=cv2.imread(sys.argv[1]); o=vivid(im); cv2.imwrite(sys.argv[2],o,[cv2.IMWRITE_JPEG_QUALITY,95]); print(o.shape)
