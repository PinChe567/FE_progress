// Horizontal rectangular rail adapter. Units: mm. O is the centre of the
// rail's distal end face. +X goes toward the fly, +Z is vertical.
// The original clamp head is removed; no proprietary hole or thread is used.
part="assembly"; // [assembly,saddle,jaw,hardware,rail_reference]
rail_height=32;             // measure across Z on the loaded, rigid rail
rail_thickness=12;          // measure across Y; nominal only
pad_rise=34;                // centre of rail to plane under 40-degree dock
fit_clearance=0.4;
m4_length=40;
$fn=56;

rail_half_z=rail_height/2;
rail_half_y=rail_thickness/2;
grip_length=32;
pad_x=4;
roof_z=pad_rise-7;
fastener_z=rail_half_z+5.5;
screw_x=[-25.5,-7];
land_top=rail_half_z-0.5;
land_bottom=land_top-2.8;
head_y=rail_half_y+11;
nut_y=-rail_half_y-9;
eps=0.03;

module box(x0,x1,y0,y1,z0,z1){
    translate([x0,y0,z0]) cube([x1-x0,y1-y0,z1-z0]);
}
module zpin(x,y,z0,z1,diameter,sides=$fn){
    translate([x,y,z0]) cylinder(h=z1-z0,d=diameter,$fn=sides);
}
module ypin(x,y0,y1,z,diameter,sides=$fn){
    translate([x,y0,z]) rotate([-90,0,0]) cylinder(h=y1-y0,d=diameter,$fn=sides);
}
module slab(x0,x1,y0,y1,z0,z1,r){
    hull() for(x=[x0+r,x1-r],y=[y0+r,y1-r])
        zpin(x,y,z0,z1,2*r,32);
}
module both_z(){children();mirror([0,0,1])children();}
module both_y(){children();mirror([0,1,0])children();}
module m4_clearance(){
    for(x=screw_x,z=[-fastener_z,fastener_z])
        ypin(x,nut_y-2,head_y+2,z,4.5);
}
// Common jaw drawn on the +Y face; mirror for the separate rear jaw.
// The two edge lands contact the broad outer faces alongside the centre slot.
module cheek(relief,out_y){
    box(-grip_length,0,rail_half_y+relief,out_y,
        -fastener_z-5,fastener_z+5);
    both_z(){
        box(-grip_length,0,rail_half_y,rail_half_y+relief+eps,land_bottom,land_top);
        box(-grip_length,0,rail_half_y+fit_clearance,rail_half_y+relief+eps,
            rail_half_z+fit_clearance,fastener_z+5);
    }
}
// Two strips on TOP of the end of the rail carry the vertical load.
// Small front toes set insertion depth. The centre stays open for the original rod.
module crown_land(){
    y0=rail_half_y-3.15;
    y1=rail_half_y-0.5;
    box(-grip_length,0,y0,y1,rail_half_z,roof_z+eps);
    box(-2,2,y0,y1,rail_half_z,roof_z+eps);
    box(0,2,y0,y1,rail_half_z-3.2,rail_half_z+eps);
}
module dock_holes(){
    for(y=[-10,10]){
        // Ordinary M3 nut, side-fed from +X. The pocket ceiling is the datum.
        zpin(pad_x,y,pad_rise-6.75,pad_rise-4.15,5.85/cos(30),6);
        box(pad_x,pad_x+19,y-5.85/2,y+5.85/2,pad_rise-6.75,pad_rise-4.15);
        zpin(pad_x,y,roof_z-1,pad_rise+.15,3.55);
    }
}
module saddle(){
    difference(){
        union(){
            cheek(6,head_y);
            // Connect the fixed cheek to the roof. The loose jaw stops below it.
            box(-grip_length,0,rail_half_y+6,head_y,fastener_z+4.3,roof_z+eps);
            both_y()crown_land();
            slab(-grip_length,pad_x+17,-14.8,head_y,roof_z,pad_rise,2.0);
            for(dx=[-5,8])translate([pad_x+dx,0,pad_rise-eps])
                cylinder(h=1.4+eps,d1=2,d2=1.85);
        }
        m4_clearance();
        dock_holes();
    }
}
module jaw(){
    difference(){
        mirror([0,1,0])cheek(5.4,-nut_y);
        m4_clearance();
    }
}
module washer_y(x,y0,y1,z,od,id){
    difference(){ypin(x,y0,y1,z,od);ypin(x,y0-.1,y1+.1,z,id);}
}
module washer_z(x,y,z0,z1,od,id){
    difference(){zpin(x,y,z0,z1,od);zpin(x,y,z0-.1,z1+.1,id);}
}
module hardware(){
    for(x=screw_x,z=[-fastener_z,fastener_z]){
        washer_y(x,head_y,head_y+.8,z,9,4.3);
        washer_y(x,nut_y-.8,nut_y,z,9,4.3);
        difference(){
            union(){
                ypin(x,head_y+.8-m4_length,head_y+.8+eps,z,4);
                ypin(x,head_y+.8,head_y+4.8,z,7);
            }
            ypin(x,head_y+2.65,head_y+5,z,3/cos(30),6);
        }
        difference(){
            ypin(x,nut_y-.8-5,nut_y-.8,z,7/cos(30),6);
            ypin(x,nut_y-.9-5,nut_y-.7,z,4.05);
        }
    }
    for(y=[-10,10]){
        s=pad_rise+4.5;
        washer_z(pad_x,y,pad_rise+4,s,6,3.25);
        difference(){
            union(){zpin(pad_x,y,s-12,s+eps,3);zpin(pad_x,y,s,s+3,5.5);}
            zpin(pad_x,y,s+1.2,s+3.1,2.5/cos(30),6);
        }
        difference(){
            zpin(pad_x,y,pad_rise-6.55,pad_rise-4.15,5.5/cos(30),6);
            zpin(pad_x,y,pad_rise-6.6,pad_rise-4.1,3.03);
        }
    }
}
module rail_reference(){
    box(-115,0,-rail_half_y,rail_half_y,-rail_half_z,rail_half_z);
}
module dock(){
    translate([pad_x,0,pad_rise]){
        color("#267a74")import("../STL/Tail_Dock_40.stl",convexity=10);
        translate([0,0,20])rotate([0,40,0]){
            color("#e1aa65")import("../STL/Tail_Key.stl",convexity=10);
            translate([-11.5,-10.9,-.75])
                color("#476e8d")import("../STL/Tail_Keeper.stl",convexity=10);
        }
    }
}
assert(rail_half_y>3.3 && rail_half_z>7 && fit_clearance>0);
assert(roof_z>fastener_z+5.2 && roof_z<fastener_z+50,
       "Roof must clear the loose jaw and keep the fixed cheek connected.");
if(part=="saddle")saddle();
if(part=="jaw")jaw();
if(part=="hardware")hardware();
if(part=="rail_reference")rail_reference();
if(part=="assembly"){
    color("#4f8d7e")saddle();
    color("#80aba9")jaw();
    color("silver")hardware();
    color("#394651",.4)rail_reference();
    dock();
}
