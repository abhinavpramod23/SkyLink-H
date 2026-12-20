"""Compare OpenRocket flight exports: apogee, drift, and how far apart the trajectories look from the
ground station at (2000 m E, 0 m N). Run: python compare_flights.py flight.csv flight_w6.csv ..."""
import sys, numpy as np
def load(f):
    hdr=[l for l in open(f,encoding='utf-8') if l.startswith('# Time')][0].lstrip('# ').strip().split(',')
    d=np.genfromtxt(f,delimiter=',',comments='#')
    c=lambda n:d[:,[i for i,h in enumerate(hdr) if h.startswith(n)][0]]
    ev=[l.strip() for l in open(f,encoding='utf-8') if 'Event' in l]
    w=[l for l in open(f,encoding='utf-8') if l.startswith('#')][:3]
    return dict(t=c('Time'),h=c('Altitude ('),e=c('Position East'),n=c('Position North'),v=c('Total velocity'),rr=c('Roll rate'),wind=c('Wind velocity'),wd=c('Wind direction'),ev=ev)
GS=np.array([2000.0,0.0,0.0])
runs={f:load(f) for f in sys.argv[1:]}
for f,r in runs.items():
    ia=np.argmax(r['h']); il=-1
    print(f"{f.split('/')[-1]}: wind {np.nanmean(r['wind'][:200]):.1f} m/s dir {np.nanmedian(r['wd']):.0f}; apogee {r['h'][ia]:.0f} m at {r['t'][ia]:.1f}s, apogee pos E {r['e'][ia]:.0f} N {r['n'][ia]:.0f} m; landing E {r['e'][il]:.0f} N {r['n'][il]:.0f}; rod v {r['v'][np.argmin(abs(r['t']-0.2))]:.1f}; max roll {np.nanmax(abs(r['rr'])):.0f}")
# angular separation seen from GS between runs at same times during ascent
fs=list(runs); ref=runs[fs[0]]
for f in fs[1:]:
    r=runs[f]; T=np.arange(3,min(ref['t'][np.argmax(ref['h'])],r['t'][np.argmax(r['h'])]),0.5)
    def u(R):
        p=np.column_stack([np.interp(T,R['t'],R['e']),np.interp(T,R['t'],R['n']),np.interp(T,R['t'],R['h'])])-GS
        return p/np.linalg.norm(p,axis=1)[:,None]
    ang=np.degrees(np.arccos(np.clip((u(ref)*u(r)).sum(1),-1,1)))
    print(f"angle between {fs[0].split('/')[-1]} and {f.split('/')[-1]} seen from GS (t=3s..apogee): max {ang.max():.2f} deg, mean {ang.mean():.2f} deg")
