"""Figure 1 holder. draw_holder(fig, rect) accepts normalized figure coordinates.

Source: PinChe567/Drosophila-Exp-Tool, index.html, revision
cf4966f70c2b410d2346cdae7d3f6cdd4694f376, lines 67–88 (dimension
table and embedded mesh). This is a new, analytic vector projection of the
published nominal geometry. It uses no mesh payload, external image or typeface.
Plate and ball dimensions are design values in mm, not calibrated measurements
of the recorded experimental hardware.
"""
import numpy as np
from matplotlib.patches import Polygon, Circle
from scipy.spatial import ConvexHull

INK = '#273333'
BALL = '#176a66'
LINE = .45
ROOT_HALF = 24.75
PLATE_H = 5.0
BALL_R = 3.5
SOCKET_R = 3.75
FLOOR_H = 2.6
FLOOR_R = 7.7
OPENING_R = 10.1
THROAT_R = (SOCKET_R**2 - FLOOR_H**2)**.5

# Parallel projection looking down from (x, y, z). Increasing z is up on the page.
AZ, EL = np.deg2rad([41,43])
CS, SN = np.cos(AZ), np.sin(AZ)
HIGH, PLAN = np.sin(EL), np.cos(EL)


def project(points, z):
    x, y = np.asarray(points, dtype=float).T
    return np.column_stack((-x*SN + y*CS, -(x*CS + y*SN)*HIGH + z*PLAN))


def ring(radius, ctr=(0.,0.), count=128):
    a = np.linspace(0., 2*np.pi, count, endpoint=False)
    return np.column_stack((ctr[0]+radius*np.cos(a), ctr[1]+radius*np.sin(a)))


def rectangle():
    pts = []
    for corner in range(4):
        start = corner*np.pi/2
        cx = np.cos(start+np.pi/4)*(ROOT_HALF-1)*2**.5
        cy = np.sin(start+np.pi/4)*(ROOT_HALF-1)*2**.5
        for a in np.linspace(start, start+np.pi/2, 9):
            pts.append((cx+np.cos(a), cy+np.sin(a)))
    return np.array(pts)


def polygon(ax, points, face, edge='none', lw=LINE, **kwargs):
    obj = Polygon(points, closed=True, facecolor=face, edgecolor=edge,
                  linewidth=lw, joinstyle='round', **kwargs)
    ax.add_patch(obj)
    return obj


def draw_plate(ax):
    outline = rectangle()
    bottom, middle, top = [project(outline,z) for z in (-PLATE_H,0,PLATE_H)]
    # One silhouette under the side surfaces avoids anti-alias seams at the rounded corners.
    hull_points = np.concatenate((bottom, top))
    polygon(ax,hull_points[ConvexHull(hull_points).vertices], '#bdc8c7', INK)
    for i,p in enumerate(outline):
        j = (i+1)%len(outline)
        dx,dy = outline[j]-p
        normal = np.array((dy,-dx))/np.hypot(dx,dy)
        if normal @ [CS,SN] <= 0:
            continue
        shade = np.clip((normal[0]+1)*.5,0,1)
        gray = .71 + .13*shade
        upper = (gray,gray+.025,gray+.02)
        lower = tuple(max(0,c-.065) for c in upper)
        for hi,lo,col in ((middle,bottom,lower),(top,middle,upper)):
            polygon(ax,[hi[i],hi[j],lo[j],lo[i]],col)
        ax.plot(*middle[[i,j]].T,color='#5a6664',lw=.40,solid_capstyle='round')
    polygon(ax,top,'#e7eae8',INK)
    for cx in (-20,20):
        for cy in (-20,20):
            projected = project(ring(1.5,(cx,cy)),PLATE_H)
            polygon(ax,projected,'#6c7775','#53615f',lw=.38)
    # A 45-degree bevel connects the two concentric rings. Facets use only neutral shading.
    rim = project(ring(OPENING_R),PLATE_H)
    floor = project(ring(FLOOR_R),FLOOR_H)
    mask = polygon(ax,rim,'#b6bebe',INK,.47)
    axis_light = np.array([-.75,.66])
    for i in range(len(rim)):
        j = (i+1)%len(rim)
        theta = (i+.5)*2*np.pi/len(rim)
        shade = (np.array([np.cos(theta),np.sin(theta)]) @ axis_light + 1)/2
        gray = .71+.15*shade
        face = polygon(ax,[rim[i],rim[j],floor[j],floor[i]],(gray,gray+.015,gray+.01),antialiased=False)
        face.set_clip_path(mask)
    floor_patch = polygon(ax,floor,'#dbe0dd','#77817d',.35)
    floor_patch.set_clip_path(mask)
    throat = project(ring(THROAT_R),FLOOR_H)
    throat_patch = polygon(ax,throat,'#73807e','#4b5856',.36)
    # Through the hole one sees the projected sphere. Above the floor the exposed
    # cap is rendered separately, since the ball's pole sits 0.9 mm above that floor.
    spherical_silhouette = Circle((0,0),BALL_R,fc=BALL,ec='none')
    ax.add_patch(spherical_silhouette)
    spherical_silhouette.set_clip_path(throat_patch)
    cap = np.concatenate([project(ring(np.sqrt(max(0., BALL_R**2-z*z)),count=52), z)
                          for z in np.linspace(FLOOR_H,BALL_R,14)])
    polygon(ax,cap[ConvexHull(cap).vertices],BALL)
    ax.set_xlim(-37,37)
    ax.set_ylim(-28,30)
    ax.set_aspect('equal',adjustable='box')
    ax.axis('off')


def draw_socket(ax):
    xwall = 10.8
    arc_z = np.linspace(0,FLOOR_H,64)
    arc = np.column_stack((np.sqrt(SOCKET_R**2-arc_z**2),arc_z))
    # Verified against the HTML's A–A cap: (3.75, 0), (2.7023, 2.6),
    # (7.7, 2.6), (10.1, 5), and the corner of the full-width plate (24.75, 5).
    region = np.vstack(([xwall,0],arc,[FLOOR_R,FLOOR_H],[OPENING_R,PLATE_H],[xwall,PLATE_H]))
    for direction in (-1,1):
        for vertical in (-1,1):
            poly = region*[direction,vertical]
            polygon(ax,poly,'#d2d9d7' if vertical<0 else '#e4e8e6',INK,.5)
    ax.add_patch(Circle((0,0),BALL_R,facecolor=BALL,edgecolor='#214f4e',linewidth=.42))
    # Label the nominal ball used in the drawing, separate from the 8 mm recorded setting.
    ax.annotate('Ø7 mm ball',xy=(1.48,2.3),xytext=(1.0,7.2),color=INK,
                ha='center',va='bottom',fontsize=6.2,
                arrowprops=dict(arrowstyle='-',lw=.5,color=INK,shrinkA=1,shrinkB=0))
    ax.annotate('Ø7.5 mm socket',xy=(3.59,-1.05),xytext=(1.1,-7.15),color=INK,
                ha='center',va='top',fontsize=6.0,
                arrowprops=dict(arrowstyle='-',lw=.5,color=INK,shrinkA=1,shrinkB=0))
    # Broken edges at +/- 10.8 mm indicate that this detail is cropped.
    for sign in (-1,1):
        xx=xwall*sign
        for z in (-2.35,2.35):
            ax.plot([xx-.28,xx+.28],[z-.39,z+.39],linewidth=1.65,color='white',
                    solid_capstyle='butt')
            ax.plot([xx-.28,xx+.28],[z-.39,z+.39],linewidth=.43,color=INK)
    ax.set_xlim(-12.5,12.5)
    ax.set_ylim(-9.1,9.4)
    ax.set_aspect('equal',adjustable='box')
    ax.axis('off')


def draw_holder(fig, rect):
    """Place an assembled orthographic view and central section of the nominal CAD."""
    left,bottom,width,height=rect
    def sub(x,y,w,h):
        return fig.add_axes([left+width*x,bottom+height*y,width*w,height*h])
    outline=sub(.015,.08,.505,.78)
    draw_plate(outline)
    # Separate true image-plane scale: an orthographic projection has no perspective shrinkage.
    outline.plot([-31,-21],[-25,-25],color=INK,lw=1.0,solid_capstyle='butt')
    outline.text(-26,-27.1,'10 mm',fontsize=5.7,color=INK,ha='center',va='top',clip_on=False)
    detail = sub(.55,.04,.446,.84)
    draw_socket(detail)
    for xx,name in ((.02,'Assembled holder'),(.55,'Socket section')):
        fig.text(left+xx*width,bottom+.91*height,name,fontsize=6.4,color=INK,
                 ha='left',va='center')
