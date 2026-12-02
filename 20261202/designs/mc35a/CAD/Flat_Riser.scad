// Flat-mounted MC-35A. Millimetres. Original two-slot plate lies flat.
// Local origin is the projection of the plate centre onto the TOP of the common board.
// +X = rail pointing at fly; +Z up. STL is the positive-Y support, resting at z=0.
// Print TWO identical supports; rotate the second 180 degrees in the board plane.
part = "pair"; // [one,pair,hardware,board,original_plate_reference,layout]
rise = 45.4;       // EXAMPLE ONLY. Measure with stage at intended travel midpoint.
pitch = 62;        // Real inter-slot distance in X, not a Narishige specification.
bolt_span = 30;    // Selected transverse spacing within the original slots.
plate_t = 4;       // Measure OEM plate thickness and obstruction near screw heads.
board_t = 18;      // Hard plywood; board must lie fully supported on tabletop.
upper_L = 16;      // M4 socket head length below head; re-evaluate after measurement.
lower_L = 35;      // M5 90-degree flat head, overall length including head.
lower_head = 10;   // Adjust countersink diameter to suit the ACTUAL supplied head.
base_board_w = 480;
base_board_d = 380;
// Global board lower-left corner is (28,62), plate centre (411.06,157.94).
plate_on_board = [383.06, 95.94];  // measured from board LEFT/FRONT corner, mm
yaw = 150;                        // +board X to wearer's right, +board Y to rear
$fn=48;
half=bolt_span/2;
sx=pitch/2;
ax=sx+14;
foot_t=6;
top_t=5;
ear_y=34;
nut_af=7.48;
nut_top=rise-4.8;
nut_floor=nut_top-3.7;
eps=.014;

module block(x0,x1,y0,y1,z0,z1) {
    translate([x0,y0,z0])cube([x1-x0,y1-y0,z1-z0]);
}
module zp(x,y,z0,z1,d,n=$fn){translate([x,y,z0])cylinder(d=d,h=z1-z0,$fn=n);}
module flat_slab(x0,x1,y0,y1,z0,z1,r=3) {
    hull()for(x=[x0+r,x1-r],y=[y0+r,y1-r])zp(x,y,z0,z1,2*r);
}
module af(x,y,z0,z1,across) {
    // Flats normal to X retain the nut while it is inserted from +Y.
    translate([x,y,z0])rotate([0,0,30]) cylinder(d=across/cos(30),h=z1-z0,$fn=6);
}
module washer(x,y,z0,z1,od,id){
    difference(){zp(x,y,z0,z1,od);zp(x,y,z0-eps,z1+eps,id);}
}
module footing_local(){
    flat_slab(-ax-14,ax+14,-12,46,0,foot_t);
}
module nut_post(x){
    // A continuous material column surrounds each clamping screw and nut pocket.
    block(x-7.5,x+7.5,-11,11,foot_t-eps,rise-eps);
}
module triangular_web(x) {
    // Open transverse ribs tie the upper bearing rails into the outboard foot.
    hull() {
        block(x-2.5,x+2.5,7,10,foot_t-eps,rise-4);
        block(x-2.5,x+2.5,8,32,foot_t-eps,foot_t+1.5);
    }
}
module core(){
    union(){
        footing_local();
        // Only the region below the fixed slot plate is a raised bearing face.
        // The longer and wider lower foot creates the footprint on the common board.
        flat_slab(-sx-7.4,sx+7.4,-12,12,rise-top_t,rise,2.0);
        block(-sx-7.5,sx+7.5,-10.7,-6.5,foot_t-eps,rise-top_t+eps);
        for(x=[-sx,sx])nut_post(x);
        for(x=[-sx+12,0,sx-12])triangular_web(x);
    }
}
module upper_hole(x) {
    zp(x,0,rise-19,rise+eps,4.5);
    af(x,0,nut_floor,nut_top,nut_af);
    block(x-nut_af/2,x+nut_af/2,0,20,nut_floor,nut_top);
}
module one(){
    translate([0,half,0])difference(){
        core();
        for(x=[-sx,sx])upper_hole(x);
        for(x=[-ax,ax])zp(x,ear_y,-eps,foot_t+eps,5.6);
    }
}
module pair(){
    one();rotate([0,0,180])one();
}
module upper_hardware(x,y){
    // Side-loaded M4 normal hex nut is drawn at the loaded roof of its pocket.
    z=rise+plate_t+1;
    difference(){af(x,y,nut_top-3.2,nut_top,7);zp(x,y,nut_top-3.3,nut_top+.1,4.05);}
    washer(x,y,rise+plate_t,z,12,4.3);
    difference(){
        union(){zp(x,y,z-upper_L,z+eps,4);zp(x,y,z,z+4,7);}
        af(x,y,z+2,z+4.1,3.0);
    }
}
module lower_hardware(x,y){
    hd=(lower_head-5)/2;
    translate([x,y,-board_t])cylinder(d1=lower_head,d2=5,h=hd);
    zp(x,y,-board_t+hd-eps,-board_t+lower_L,5);
    washer(x,y,foot_t,foot_t+1.2,12,5.3);
    difference(){af(x,y,foot_t+1.2,foot_t+6.2,8);zp(x,y,foot_t+1.1,foot_t+6.3,5.05);}
}
module hardware(){
    for(x=[-sx,sx],y=[-half,half])upper_hardware(x,y);
    for(x=[-ax,ax],y=[-(half+ear_y),half+ear_y])lower_hardware(x,y);
}
module on_board(){
    translate([plate_on_board[0],plate_on_board[1],0])rotate([0,0,yaw])children();
}
module board(){
    difference(){
        block(0,base_board_w,0,base_board_d,-board_t,0);
        on_board()for(x=[-ax,ax],y=[-(half+ear_y),half+ear_y]){
            zp(x,y,-board_t-eps,eps,5.6);
            translate([x,y,-board_t-eps])cylinder(d1=lower_head+2*eps,d2=5.6,
                h=(lower_head-5.6)/2+eps);
        }
    }
}
module stock_plate_ref(){
    difference(){
        flat_slab(-sx-7.5,sx+7.5,-33,33,rise,rise+plate_t,1.6);
        for(x=[-sx,sx])hull()for(y=[-22,22])zp(x,y,rise-eps,rise+plate_t+eps,5);
    }
}
assert(rise-19>foot_t && sx>15 && half>=12 && lower_head>5.6,
    "Use a shorter screw bore, rearrange the webs, or widen the base if the current features overlap.");
assert(nut_floor>foot_t+3);
if (part=="one")one();
if (part=="pair")pair();
if (part=="hardware")hardware();
if (part=="original_plate_reference")stock_plate_ref();
if (part=="board")board();
if (part=="layout"){
    color("#ccb798")board();
    on_board(){
        color("#25967e")pair();
        color("#5b6870")stock_plate_ref();
        color("#b7b9bb")hardware();
    }
}
