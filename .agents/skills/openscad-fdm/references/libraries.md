# OpenSCAD: что переиспользовать для FDM

По умолчанию сохраняй модель автономной. Если техника уже есть в зависимостях проекта, используй её. Не устанавливай библиотеки ради одного вычитания. Если зависимость оправдана, согласуй её, укажи ревизию и проверь экспорт на машине пользователя. Для разовой проверки можно указать в OPENSCADPATH родительский каталог библиотеки только на время команды. Не смешивай одноимённые teardrop из разных библиотек. Все блоки ниже — **отдельные** примеры; каждый экспортирован в бинарный STL в OpenSCAD 2021.01, не испытан в печати. Размеры примерные.

## Круглый штифт: проход или фиксация?

- Свободный проход: реши задачу нависания и огранки (ниже). Это не способ создать натяг.
- Локальный контакт в жёстком гнезде: автономный fdm_ribbed_bore() из assets/pin_fits.scad оставляет три выступа с заходом.
- Самоцентрирование с податливыми контактами: fdm_fin_bore() из того же файла оставляет наклонные плавники. Это экспериментальная геометрия, не расчёт усилия. Не заменяй ею нагруженный подшипник без испытаний.
- Для разъёмного **печатного штифта с защёлкой** см. [BOSL2 snap_pin и snap_pin_socket](https://github.com/BelfrySCAD/BOSL2/blob/e3d33174a6c971cccd78fd3d7913c18387b89a43/joiners.scad#L910); для **квадратного** — [NopSCADlib press_fit](https://github.com/nophead/NopSCADlib/blob/7db2734fb6e4298f5840863b628861991e7d6c84/printed/press_fit.scad#L31). Ни один не эквивалентен упругой втулке для гладкого круглого вала.

Для автономных модулей перенеси pin_fits.scad рядом с исходником проекта и подключи через `use <pin_fits.scad>`. Оба модуля вычитай из сплошной заготовки, не из готового цилиндрического отверстия. Ось Z, начало на нижней плоскости, h — толщина, заход со стороны +Z. contact_d = диаметр штифта + **диаметральная** поправка; минус означает натяг. Радиус свободной полости равен contact_d/2 + relief. Оставь материал за этой окружностью, проверь толщину и свободный ход плавников. Не допускай сращивания соседних плавников при нарезке.

Печатай парный пробник в рабочей ориентации с нужным материалом. Слева выступы, справа плавники. Меняй rib_delta и fin_delta отдельно; проверь реальной ответной деталью заход, люфт и удержание после нескольких циклов. Пути в команде — от корня навыка, OUT — временный каталог.

```sh
openscad --export-format binstl -D 'pin_d=12' -o "$OUT/fits.stl" assets/pin_coupon.scad
python3 scripts/check_stl.py "$OUT/fits.stl" --shells 2
```

## Проход штифта и кромки

**BOSL2 2.0.794** — удобно, когда нужны сразу несколько функций. Слева [капля](https://github.com/BelfrySCAD/BOSL2/blob/e3d33174a6c971cccd78fd3d7913c18387b89a43/shapes3d.scad#L5035) вдоль Y, в центре [цилиндр](https://github.com/BelfrySCAD/BOSL2/blob/e3d33174a6c971cccd78fd3d7913c18387b89a43/shapes3d.scad#L2923) вдоль Z, справа [шестиугольник](https://github.com/BelfrySCAD/BOSL2/blob/e3d33174a6c971cccd78fd3d7913c18387b89a43/shapes2d.scad#L769) вершиной вверх. На [заготовке](https://github.com/BelfrySCAD/BOSL2/blob/e3d33174a6c971cccd78fd3d7913c18387b89a43/shapes3d.scad#L388) нижняя фаска. ang — угол стороны от Z, а не угол при вершине. cap_h — от оси, оставь выше радиуса; убери cap_h для острой крыши. circum компенсирует огранку, не усадку. У многоугольника id — диаметр вписанной окружности.

```openscad
include <BOSL2/std.scad>
$fn=64;
difference(){
 cuboid([40,12,12],chamfer=0.6,edges=BOTTOM,anchor=BOTTOM);
 translate([-12,0,6]) teardrop(d=6.1,l=14,ang=45,cap_h=3.45,circum=true);
 translate([0,0,6]) cyl(d=6.1,h=14,circum=true);
 translate([12,0,6]) rotate([90,0,0]) linear_extrude(14,center=true) regular_ngon(n=6,id=6.1,align_tip=[0,1]);
}
```

**MCAD** — проверь, нет ли уже в комплекте OpenSCAD. [teardrop](https://github.com/openscad/MCAD/blob/bd0a7ba3f042bfbced5ca1894b236cea08904e26/teardrop.scad#L23) здесь вдоль X: angle поворачивает ось, не меняет угол крыши. [polyhole](https://github.com/openscad/MCAD/blob/bd0a7ba3f042bfbced5ca1894b236cea08904e26/polyholes.scad#L5) компенсирует огранку. Локальная поставка старее GitHub, поэтому пример опирается на общую часть API, без flat_teardrop.

```openscad
use <MCAD/polyholes.scad>
use <MCAD/teardrop.scad>
difference(){
 translate([-6,-12,0]) cube([12,24,12]);
 translate([0,-6,6]) teardrop(radius=3.05,length=14,angle=90);
 translate([0,6,-1]) polyhole(h=14,d=6.1);
}
```

**NopSCADlib** — [teardrop_plus](https://github.com/nophead/NopSCADlib/blob/7db2734fb6e4298f5840863b628861991e7d6c84/utils/core/teardrops.scad#L93) учитывает высоту слоя. Нужен поворот из XY. По умолчанию вершина усечена, для острой добавь truncate=false. Для послойного профиля см. [horihole](https://github.com/nophead/NopSCADlib/blob/7db2734fb6e4298f5840863b628861991e7d6c84/utils/horiholes.scad#L38).

```openscad
$layer_height=0.2;
use <NopSCADlib/utils/core/global.scad>
difference(){
 translate([-10,-6,0]) cube([20,12,12]);
 translate([0,0,6]) rotate([90,0,0]) teardrop_plus(h=14,r=3.05);
}
```

## Отверстие в крыше полости

**Без удаления пластика:** [NopSCADlib hanging_hole](https://github.com/nophead/NopSCADlib/blob/7db2734fb6e4298f5840863b628861991e7d6c84/utils/hanging_hole.scad#L25) — вертикальный канал над широкой полостью, а не горизонтальная капля. Дочерний 2D-контур задаёт полость снизу, z — высота её потолка от стола, ir — радиус сквозного канала. Модуль сам вырезает нижнюю полость. Нужен постоянный слой, z кратно ему; не сдвигай модуль по Z относительно стола без пересчёта. В примере проверь переходы на 8,0 / 8,2 / 8,4 мм и направления мостов в слайсере. Не подразумевай, что слайсер повторит ожидаемые направления.

```openscad
$layer_height=0.2;
use <NopSCADlib/utils/hanging_hole.scad>
difference(){
 translate([-10,-10,0]) cube([20,20,12]);
 hanging_hole(z=8,ir=3.05,h=5) circle(d=13,$fn=64);
 translate([0,0,7.99]) cylinder(d=6.1,h=5,$fn=64);
}
```

Последнее вычитание сохраняет чистый проход: в этом тесте при слое 0,2 мм без него STL содержал пересекающие ось грани на Z=8,4 мм, хотя bad_edges=0. С вычитанием при слоях 0,2 и 0,25 мм прошли проверки `--clear z 0 0 --clear z 3 0 --clear z 0 -3`. При адаптации меняй оба диаметра согласованно и проверяй переходы в сечении.

**С удалением пластика:** если есть доступ, достаточно разнести два вычитания на один фактический слой. До удаления мембраны осевая проверка --clear должна показать препятствие. Проверь непрерывность моста в нарезке и укажи, где удалить мембрану.

```openscad
layer=0.2;
roof=8;
difference(){
 translate([-10,-10,0]) cube([20,20,12]);
 translate([0,0,-0.1]) cylinder(d=13,h=roof+0.1,$fn=64);
 translate([0,0,roof+layer]) cylinder(d=6.1,h=5,$fn=64);
}
```

## Крепёж и усиление

[BOSL2 screw_hole](https://github.com/BelfrySCAD/BOSL2/blob/e3d33174a6c971cccd78fd3d7913c18387b89a43/screws.scad#L861) и [nut_trap_inline](https://github.com/BelfrySCAD/BOSL2/blob/e3d33174a6c971cccd78fd3d7913c18387b89a43/screws.scad#L1838): проход под М3 и карман сверху; для боковой установки см. [nut_trap_side](https://github.com/BelfrySCAD/BOSL2/blob/e3d33174a6c971cccd78fd3d7913c18387b89a43/screws.scad#L1754). Подбирай глубину под реальную гайку и проверяй доступ. [BOLTS](https://github.com/boltsparts/BOLTS/blob/05a2acd1f77737789a313b4c77f1f8eea35da256/Readme.rst#L47) полезен для моделей стандартных комплектующих, не нужен ради формы отверстия.

```openscad
include <BOSL2/std.scad>
include <BOSL2/screws.scad>
$fn=32;
difference(){
  cuboid([18,18,8],anchor=BOTTOM);
  up(4) screw_hole("M3",length=10,thread=false,anchor=CENTER);
  up(8.1) nut_trap_inline(l=3,spec="M3");
}
```

Для лёгких решётчатых стенок см. [BOSL2 sparse_wall](https://github.com/BelfrySCAD/BOSL2/blob/e3d33174a6c971cccd78fd3d7913c18387b89a43/walls.scad#L51), задавай max_bridge по пробнику. Для одной косынки, разгрузки угла или канавки под шов проще локальная геометрия. В последнем случае направь шов в канавку в слайсере.
