// Plan-view 90-degree side approach for the imperial Thorlabs AP90. Units: mm.
// Origin: midpoint of the two outer tapped holes in the three-hole cross row.
// AP90 top: Z=0, its wing points along +X away from the manipulator.
// Stand in the LED opening and look at the ball. Left stage is the stock STL.
// With the left stage, rotate the UNCHANGED wedge +90 about Z and place its
// centre at (22,24,12). Pen butt is (22,24,32) and its needle points along +Y.
// With a right stage these become (22,-24,12), (22,-24,32), -90 and -Y.
part = "adapter"; // [adapter,mounting_hardware,wedge_hardware,riser_hardware]
stage_on_right = false; // mirror the adapter only; export the same two original wedges
$fn=64;
tap_pitch=25.4;
pad_x=22;
pad_y=24;
deck=12;
flange=6;
seat_z=7.58;

module box(x0,x1,y0,y1,z0,z1) {
    translate([x0,y0,z0]) cube([x1-x0,y1-y0,z1-z0]);
}
module round_z(x,y,z0,z1,d) {
    translate([x,y,z0]) cylinder(h=z1-z0,d=d);
}
module hex_z(x,y,z0,z1,across_flats) {
    translate([x,y,z0]) rotate([0,0,30])
        cylinder(h=z1-z0,d=across_flats/cos(30),$fn=6);
}
module seat_pillars(z0,z1) {
    // Pad corners: wedge footprint transformed by 90 deg. Minimum extra edge = 1 mm.
    for (x=[pad_x-13,pad_x+13], y=[pad_y-6,pad_y+13])
        round_z(x,y,z0,z1,4);
}
module flange_pillars(z0,z1) {
    for(x=[-8,7], y=[-tap_pitch/2-7.5,tap_pitch/2+7.5])
        round_z(x,y,z0,z1,4);
}
module wedge_studs() {
    for(delta=[-5,8])
        translate([pad_x,pad_y+delta,deck-.02])
            cylinder(h=1.42,d1=2,d2=1.85);
}
module direction_mark() {
    // Recessed arrow between the large washers points along the pen toward the arena.
    translate([0,0,flange-.55]) linear_extrude(.65)
        polygon([[-.72,-2.9],[.72,-2.9],[.72,.45],[2.15,.45],[0,3.1],[-2.15,.45],[-.72,.45]]);
}
module adapter() {
    difference() {
        union() {
            // Broad, continuous flat underside from the mounting flange to both M3 columns.
            hull(){flange_pillars(0,flange);seat_pillars(0,flange);}
            // Full-width haunch blends the tall wedge seat into the fixed flange.
            hull() {
                for(y=[-8,14]) round_z(5,y,0,flange,5);
                seat_pillars(0,deck);
            }
            wedge_studs();
        }
        for(s=[-1,1]) {
            // Central row of the AP90 cross. The second clearance is relieved transversely.
            hull() for(offset=(s==1 ? [-.4,.4]:[0]))
                round_z(0,s*tap_pitch/2+offset,-.1,flange+.3,6.85);
            round_z(0,s*tap_pitch/2,flange,deck+1,17);
        }
        for(x=[pad_x-10,pad_x+10]) {
            hex_z(x,pad_y,4.8,seat_z,5.84);
            // Both nuts slide in from the open, arena-facing long edge.
            // Side flats bear against the walls, so a separate wrench is unnecessary.
            box(x-2.92,x+2.92,pad_y,pad_y+17,4.8,seat_z);
            round_z(x,pad_y,1.3,deck+.15,3.55);
        }
        direction_mark();
    }
}
module ap_hardware(){
    for(s=[-1,1]) {
        y=s*tap_pitch/2;
        difference(){round_z(0,y,6,7.4,15.9); round_z(0,y,5.9,7.5,6.8);}
        difference(){
            union(){round_z(0,y,-5.3,7.45,6.35);round_z(0,y,7.4,13.75,9.6);}
            hex_z(0,y,10.7,13.9,4.7625);
        }
    }
}
module wedge_hardware(riser=false) {
    height=riser ? 185*(sin(40)-sin(30)) : 0;
    length=riser ? 40:12;
    top=deck+4+height;
    for(x=[pad_x-10,pad_x+10]){
        difference(){round_z(x,pad_y,top,top+.5,6);round_z(x,pad_y,top-.1,top+.6,3.25);}
        difference(){
            union(){round_z(x,pad_y,top+.5-length,top+.55,3);round_z(x,pad_y,top+.5,top+3.5,5.5);}
            hex_z(x,pad_y,top+1.9,top+3.65,2.5);
        }
        difference(){hex_z(x,pad_y,seat_z-2.4,seat_z,5.5);round_z(x,pad_y,seat_z-2.5,seat_z+.1,3.1);}
    }
}
module handed() {
    if(stage_on_right) mirror([0,1,0]) children();
    else children();
}
handed() {
    if(part=="adapter") adapter();
    if(part=="mounting_hardware") ap_hardware();
    if(part=="wedge_hardware") wedge_hardware();
    if(part=="riser_hardware") wedge_hardware(true);
}
