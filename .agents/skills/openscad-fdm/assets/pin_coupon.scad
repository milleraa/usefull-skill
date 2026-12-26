// Left: rigid ribs. Right: angled fins. Test with the actual pin, entry from +Z.
use <pin_fits.scad>
pin_d = 12;
rib_delta = 0.1; // diametral allowance, positive for clearance
fin_delta = -0.2; // negative for interference; test only
h = 8;
wall = 3;
fin_relief = 4;
rib_relief = 1.2;
outer_d = max(pin_d+fin_delta+2*fin_relief, pin_d+rib_delta+2*rib_relief)+2*wall;
assert(wall >= 2 && pin_d > 0 && pin_d+fin_delta > 0 && pin_d+rib_delta > 0);
for (i=[0,1]) translate([i*(outer_d+5),0,0]) difference() {
    cylinder(d=outer_d,h=h,$fn=96);
    if (i==0) fdm_ribbed_bore(h,pin_d+rib_delta,relief=rib_relief);
    else fdm_fin_bore(h,pin_d+fin_delta,relief=fin_relief);
}
