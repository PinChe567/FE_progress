// Optional spacer under the 40 deg wedge. Dimensions in mm.
inclined_pen_run=185; // Original pen butt to start of the vertical bend
$fn=48;
eps=.05;

module box(x0,x1,y0,y1,z0,z1) {
    translate([x0,y0,z0]) cube([x1-x0,y1-y0,z1-z0]);
}

module zhole(x,y,z0,z1,d) {
    translate([x,y,z0]) cylinder(h=z1-z0,d=d);
}

module slot_x(x,y,half_length,z0,z1,d) {
    hull() for(i=[-1,1]) zhole(x+i*half_length,y,z0,z1,d);
}

module pins_on_face(z) {
    for(x=[-5,8])
        translate([x,0,z-.02]) cylinder(h=1.42,d1=2,d2=1.85);
}

module height_riser() {
    h=inclined_pen_run*(sin(40)-sin(30));
    assert(h>9);
    difference() {
        union() {
            // Two widely spaced compression columns and front/rear ribs resist cantilever tilt.
            // Wide side windows open all voids to the rinse bath; both screw heads stay above wedge.
            for(z=[0,h-3.4]) hull() for(x=[-6,12]) for(y=[-12,12])
                zhole(x,y,z,z+3.4,4);
            for(y=[-10,10]) zhole(0,y,2,h-2,8.8);
            for(x=[-5.25,11.25]) box(x-1.75,x+1.75,-8,8,2,h-2);
            pins_on_face(h);
        }
        for(y=[-10,10]) zhole(0,y,-eps,h+.1,3.7);
        // Identical centering datum to the recesses on the wedge's underside.
        zhole(-5,0,-eps,1.9,2.3);
        slot_x(8,0,.4,-eps,1.9,2.3);
    }
}

height_riser();
