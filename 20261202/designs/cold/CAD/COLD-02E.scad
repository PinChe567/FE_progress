// COLD-02 Rev E | Kim-style fly pocket / dry vacuum rotor | dimensions in mm
// The primary brass drawing gives a 3 x 1 mm site and asks for three very small holes.
// Every depth, radius, port diameter, spacing, channel and tube fit below is a reconstruction.
// A/B/D/E/F retain the context of the earlier reservoir assembly. V shows only the new vacuum path.
// A B C D F: rigid resin. E: printed flexible seal, unloaded for printing.
// G H J: assembly references ONLY. Z=0 bench, X points toward the rear knob.
part="assembly";
angle=0;
pin_lift=0;
ring_lift=0;       // positive Z, push 0.40 to cross the locking shoulders
ring_angle=0;      // -34.5 opens after lifting; clockwise locks from underside
fill_z=19.04;      // preview, set to test-specific level when needed
$fn=120;
axis_z=24; shaft_r=4; wheel_r=12; index_x=43;
pin_r=1.4; pin_hole_r=1.8; bridge_top=41.5;
// The slot is a shallow circular trough. Profile radius derives from chord and sag.
slot_x=-13; slot_length=3; slot_width=1; slot_depth=.45; slot_top=.5;
pocket_r=(slot_width*slot_width+4*slot_depth*slot_depth)/(8*slot_depth);
pocket_floor=axis_z+slot_top-slot_depth;
port_d=.30; port_pitch=.75; port_throat=.40; port_relief_d=.50; port_transition=.10;
gallery_start=-14.60; gallery_small_end=-6.50; gallery_wide_start=-4.50;
gallery_start_z=axis_z-1.70; gallery_front_d=1.60; gallery_tail_d=2.40;
hose_end=65.0;
gallery_slope=(axis_z-gallery_start_z)/(hose_end-gallery_start);
function gallery_z(x)=gallery_start_z+(x-gallery_start)*gallery_slope;
index_angles=[-60,-30,0,30,60];
cx=-7; cavity_r=31.5; seal_r=34.30;
free_w=2.50; free_h=3.20; park_h=2.55; loaded_w=free_w*free_h/park_h;
function limit(n,lo,hi)=min(hi,max(lo,n));
function side_rise(y)=limit((abs(y)-11.5)/9.5,0,1);
function dry_z(y)=axis_z-sqrt(4.12*4.12-pow(min(abs(y),3.80),2))
                      +12.0*side_rise(y);
function wet_z(y)=axis_z-sqrt(5.60*5.60-pow(min(abs(y),4.50),2))
                      +11.0*side_rise(y);
function roof_z(y,wet)=wet?wet_z(y):dry_z(y);
ys=concat([-50,-21,-11.5,-4.5,-4.3,-4.1,-3.9,-3.8],
          [for(y=[-3.7:.1:3.7]) y],
          [3.8,3.9,4.1,4.3,4.5,11.5,21,50]);
module box(x0,x1,y0,y1,z0,z1){translate([x0,y0,z0])cube([x1-x0,y1-y0,z1-z0]);}
module cyl(r,z0,z1){translate([cx,0,z0])cylinder(r=r,h=z1-z0);}
module band(ri,ro,z0,z1){difference(){cyl(ro,z0,z1);cyl(ri,z0-.01,z1+.01);}}
module at_angle(a){translate([cx,0,0])rotate([0,0,a])children();}
module sector(ri,ro,a,b,z0,z1){
    translate([cx,0,0])rotate([0,0,a])rotate_extrude(angle=b-a,convexity=6)
        translate([ri,z0])square([ro-ri,z1-z0]);
}
module along_x(x0,x1,r,zc=axis_z){
    translate([x0,0,zc])rotate([0,90,0])cylinder(r=r,h=x1-x0);
}
module axial_rotation(a){
    translate([0,0,axis_z])rotate([a,0,0])translate([0,0,-axis_z])children();
}
module roof_solid(r,z0,wet){
    intersection(){
        cyl(r,z0,40);
        multmatrix([[0,0,1,-55],[1,0,0,0],[0,1,0,0],[0,0,0,1]])
            linear_extrude(height=110)
                polygon(concat([[-50,z0-1],[50,z0-1]],
                   [for(i=[len(ys)-1:-1:0]) [ys[i],roof_z(ys[i],wet)]]));
    }
}
// Two shallow, open service graduations. Read their centerlines when inverted.
module fill_marks(){
    for(a=[90,270])sector(31.35,31.88,a-6,a+6,14.67,15.13);
}
module floor_tabs(){
    // Each shelf has a high entry shoulder, a low parked pocket and a high end wall.
    for(a=[0:60:300]){
        sector(37.10,40.5,a,a+16.0,.80,3.80);
        sector(37.10,40.5,a+15.97,a+32.0,.80,3.50);
        sector(37.10,40.5,a+31.80,a+36.0,.80,4.62);
    }
}
module dry_guides(){
    difference(){
        union(){
            box(-33.3,-25.2,-6.1,6.1,18.9,29.3);
            box(9,35,-6.25,6.25,18.9,29.3);
        }
        along_x(-32.45,-25.0,4.22);
        along_x(8.85,30.12,4.55);
        along_x(30.0,35.2,4.17);
    }
    for(s=[-1,1]){
        y0=s<0?-17.7:13.5;
        box(23,46.8,y0,y0+4.2,19.90,23.10);
        box(39.2,46.8,y0,y0+4.2,22.85,bridge_top);
    }
    difference(){box(39.2,46.8,-17.7,17.7,37.5,bridge_top);
        translate([43,0,37.4])cylinder(r=1.725,h=4.4);}
}
// Stage registration: the first arrow is on the longitudinal fly axis (Y=0).
// The second supplies a separate reference for the side and yaw of the base.
// Mark both tip centres independently. Do not connect their two tips.
stage_pointer_radius = 48;       // radius from (cx,0) to each flat tip
stage_pointer_root = 41.15;      // root stays inside the original outer wall
stage_pointer_shoulder = 42.90;
stage_pointer_width = 8.00;
stage_pointer_tip_width = 0.80;
stage_pointer_h = 2.20;
stage_groove_w = 0.70;
stage_groove_depth = 0.32;

// Reused in local coordinates: X radial and Y tangential.
module stage_pointer(){
    r0=stage_pointer_root; r1=stage_pointer_shoulder; r2=stage_pointer_radius;
    w0=stage_pointer_width/2; w1=stage_pointer_tip_width/2;
    difference(){
        linear_extrude(height=stage_pointer_h)
            polygon([[r0,-w0],[r1,-w0],[r2,-w1],
                     [r2,w1],[r1,w0],[r0,w0]]);
        // Extrude a triangular V along X. Wing roots and the fluid wall stay solid.
        multmatrix([[0,0,1,42.10],[1,0,0,0],[0,1,0,0],[0,0,0,1]])
            linear_extrude(height=r2-42.10+0.2)
                polygon([[-stage_groove_w/2,stage_pointer_h],
                         [0,stage_pointer_h-stage_groove_depth],
                         [stage_groove_w/2,stage_pointer_h],
                         [stage_groove_w/2,stage_pointer_h+0.20],
                         [-stage_groove_w/2,stage_pointer_h+0.20]]);
    }
}

module body(){
    difference(){
        union(){
            roof_solid(42,10,false);
            band(40.08,42,0,10.1);
            floor_tabs();
            dry_guides();
            for(a=[180,270]) at_angle(a) stage_pointer();
        }
        // Fully exposed from below for washing, inspection and post-cure.
        roof_solid(cavity_r,-.20,true);
        fill_marks();
        // Only the land directly beneath the fly and the rear journal carry
        // the rotor in use; the upper guides also hold it during handling.
        along_x(-32.45,-25.10,4.22);
        along_x(-25.14,-20.50,4.42);
        along_x(-5.50,30.06,4.42);
        along_x(30.00,35.20,4.17);
        band(32.05,36.55,9.95,12.05);
        // Both key bores lie radially outside the continuous seal.
        for(a=[47,227])at_angle(a)translate([38.55,0,9.94])cylinder(r=1.32,h=2.42);
        // Alignment: a single notch marks entry and two marks the lock position.
        for(a=[-10.5,22.4,25.6])at_angle(a)box(40.00,41.28,-.50,.50,-.05,1.75);
    }
}
module disk(){
    union(){
        cyl(36.77,6.30,9.50);
        for(a=[47,227])at_angle(a){
            hull(){translate([35.0,0,6.30])cylinder(r=1.35,h=3.20);
                   translate([38.55,0,6.30])cylinder(r=1.35,h=3.20);}
            translate([38.55,0,9.46])cylinder(r=1.04,h=2.27);
        }
    }
}
module free_gasket(){band(seal_r-free_w/2,seal_r+free_w/2,9.5,9.5+free_h);}
module in_use_gasket(){band(seal_r-loaded_w/2,seal_r+loaded_w/2,9.50,12.05);}
module lockring(){
    difference(){
        union(){
            band(27,36.20,1.65,6.30);
            for(a=[0:60:300])sector(35.75,39.30,a+17.5,a+30.5,3.50,5.95);
            // Two opposed internal driver lobes; turn using fingers.
            for(a=[0,180])at_angle(a)hull(){
                translate([23.6,-3,2.0])cylinder(r=2.05,h=3.7);
                translate([27.4,-3,2.0])cylinder(r=2.05,h=3.7);
                translate([27.4,3,2.0])cylinder(r=2.05,h=3.7);
                translate([23.6,3,2.0])cylinder(r=2.05,h=3.7);}
        }
        at_angle(24)box(31,36.3,-.48,.48,1.60,2.55);
    }
}
module wet_void(){
    ri=seal_r-loaded_w/2;
    union(){
        roof_solid(cavity_r,9.50,true);
        fill_marks();
        cyl(ri,9.50,10);
        band(32.05,ri,9.995,12.05);
    }
}
module grip() {
    translate([46.9,0,axis_z]) rotate([0,90,0])
        linear_extrude(height=8.1)
            polygon([for(i=[0:47]) let(a=i*360/48,r=i%2==0?12:11.2)
                        [r*cos(a),r*sin(a)]]);
}
// Nominal opening 3 x 1 at the flat face. Sag = .45 on the longitudinal centre.
module fly_pocket() {
    hull() for(sign=[-1,1])
        translate([slot_x+sign*(slot_length-slot_width)/2,0,pocket_floor+pocket_r])
            sphere(r=pocket_r);
}

// One straight centreline tilts toward the rear outlet by ~1.22 degrees.
// The larger rear bore and tapered entrance provide washing access at the connector.
module vacuum_gallery() {
    multmatrix([[0,0,1,0], [1,0,0,0],
                [0,1,gallery_slope,gallery_z(0)], [0,0,0,1]])
        rotate_extrude(convexity=8)
            polygon([[0,gallery_start],[gallery_front_d/2,gallery_start],
                     [gallery_front_d/2,gallery_small_end],[gallery_tail_d/2,gallery_wide_start],
                     [gallery_tail_d/2,hose_end+0.08],[0,hose_end+0.08]]);
}
module fly_port(x) {
    throat_z=pocket_floor-port_throat;
    translate([x,0,0])
        rotate_extrude(convexity=4)
            polygon([[0,gallery_z(x)-.1],[port_relief_d/2,gallery_z(x)-.1],
                     [port_relief_d/2,throat_z-port_transition],
                     [port_d/2,throat_z],[port_d/2,axis_z+slot_top+.25],[0,axis_z+slot_top+.25]]);
}
module vacuum_path() {
    union() {
        vacuum_gallery();
        for(i=[-1:1]) fly_port(slot_x+i*port_pitch);
    }
}

// The detachable hose seats against the shoulder at x=56.8. For soft 4 mm ID tube.
// The central boss bridges the recess in the old knob without moving the indexing ring.
module hose_nipple() {
    translate([0,0,axis_z]) rotate([0,90,0])
        rotate_extrude(convexity=4)
            polygon([[0,40.75],[3.5,40.75],[3.5,55.8],[3.1,56.8],
                     [2.175,56.8],[2.075,63.8],[1.875,hose_end],[0,hose_end]]);
}
module rotor() {
    difference() {
        union() {
            difference() {
                union() {
                    along_x(-31.8,35.15,shaft_r);
                    along_x(35.05,39.2,6);
                    along_x(39,47,wheel_r);
                    grip();
                }
                box(-21.2,-7,-5,5,axis_z+slot_top,axis_z+5);
                for(a=index_angles)
                    axial_rotation(a) translate([index_x,0,axis_z+7.6])
                        cylinder(r=pin_hole_r,h=wheel_r-7.6+1);
                along_x(41,55.2,9.5);
                for(a=[45:90:315])
                    axial_rotation(a) translate([0,0,7]) along_x(38.9,41.2,2.2);
            }
            hose_nipple();
        }
        fly_pocket();
        vacuum_path();
    }
}
module pin() {
    translate([index_x,0,axis_z+8.1]) cylinder(r1=0.95,r2=pin_r,h=0.65);
    translate([index_x,0,axis_z+8.74]) cylinder(r=pin_r,h=bridge_top-(axis_z+8.74)+0.05);
    translate([index_x,0,bridge_top]) cylinder(r=3.6,h=3.2);
}

if(part=="A")body();
if(part=="B")disk();
if(part=="C")rotor();
if(part=="D")pin();
if(part=="E")free_gasket();
if(part=="F")lockring();
if(part=="G")in_use_gasket();
if(part=="H")wet_void();
if(part=="V")vacuum_path();
if(part=="J")intersection(){wet_void();box(-55,45,-48,48,8,fill_z);}
if(part=="assembly"){
color("LightSlateGray")body();color("Wheat")disk();
color("DarkOrange")axial_rotation(angle)rotor();color("DarkRed")translate([0,0,pin_lift])pin();
color("DarkCyan")in_use_gasket();translate([cx,0,ring_lift])rotate([0,0,ring_angle])translate([-cx,0,0])color("Peru")lockring();}
