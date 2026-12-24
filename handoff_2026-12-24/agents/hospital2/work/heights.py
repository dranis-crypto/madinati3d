import numpy as np
H = np.load('/home/claude/roadgen/work/terrain_-490_-1090_410_840.npz')['H']
x0, z0 = -490, -1090
def h(x, y):  # local
    X = 28 + x; Z = -150 - y
    i = (Z - z0) / 2; j = (X - x0) / 2
    i0, j0 = int(i), int(j); fi, fj = i - i0, j - j0
    a = H[i0:i0+2, j0:j0+2]
    return float(a[0,0]*(1-fi)*(1-fj)+a[0,1]*(1-fi)*fj+a[1,0]*fi*(1-fj)+a[1,1]*fi*fj) - 8.45
print('south edge road (y -45) dz vs site:')
print(' '.join('%d:%.2f' % (x, h(x, -45)) for x in range(-38, 39, 6)))
print('east road (x 44):'); print(' '.join('%d:%.2f' % (y, h(44, y)) for y in range(-39, 40, 6)))
print('north (y 45):'); print(' '.join('%d:%.2f' % (x, h(x, 45)) for x in range(-38, 39, 6)))
print('west (x -44):'); print(' '.join('%d:%.2f' % (y, h(-44, y)) for y in range(-39, 40, 6)))
print('inside site:'); print(' '.join('%.1f' % h(x, y) for y in (-30, 0, 30) for x in (-30, 0, 30)))
