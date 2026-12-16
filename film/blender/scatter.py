"""Geometry-nodes scattering with wind (grass, flowers, tree crowns, hedges)."""
import bpy

from fx import NB, sock


def scatter_modifier(target, collection, *, density, mask=None, falloff=None, scale=(0.7, 1.3),
                     align_normal=False, tilt=0.25, wind=0.12, wind_speed=0.5, keep_original=True,
                     seed=0, name='Scatter'):
    """Adds a GN modifier on `target` that instances `collection` children on its faces.

    mask:    callable(nb, pos_socket) -> bool socket (faces where instances may grow)
    falloff: callable(nb, pos_socket) -> float socket 0..1 multiplying density
    wind:    max sway angle (radians), animated with Scene Time through a noise field.
    """
    tree = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    tree.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    tree.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nb = NB(tree)
    gi = nb.n('NodeGroupInput')
    go = nb.n('NodeGroupOutput')
    pos = nb.out(nb.n('GeometryNodeInputPosition'))
    dens = density
    if falloff is not None:
        dens = nb.m('MULTIPLY', falloff(nb, pos), density)
    dist = nb.n('GeometryNodeDistributePointsOnFaces', distribute_method='RANDOM')
    nb.set(sock(dist, 'Mesh'), gi.outputs[0])
    nb.set(sock(dist, 'Density'), dens)
    nb.set(sock(dist, 'Seed'), seed)
    if mask is not None:
        nb.set(sock(dist, 'Selection'), mask(nb, pos))
    ci = nb.n('GeometryNodeCollectionInfo', transform_space='ORIGINAL')
    sock(ci, 'Collection').default_value = collection
    sock(ci, 'Separate Children').default_value = True
    sock(ci, 'Reset Children').default_value = True
    n_children = max(1, len(collection.objects))
    idx = nb.n('FunctionNodeRandomValue', data_type='INT')
    sock(idx, 'Min').default_value = 0
    sock(idx, 'Max').default_value = n_children - 1
    sock(idx, 'Seed').default_value = seed + 3
    sc = nb.n('FunctionNodeRandomValue', data_type='FLOAT')
    sock(sc, 'Min').default_value = scale[0]
    sock(sc, 'Max').default_value = scale[1]
    sock(sc, 'Seed').default_value = seed + 5
    inst = nb.n('GeometryNodeInstanceOnPoints')
    nb.set(sock(inst, 'Points'), sock(dist, 'Points', out=True))
    nb.set(sock(inst, 'Instance'), sock(ci, 'Instances', out=True))
    sock(inst, 'Pick Instance').default_value = True
    nb.set(sock(inst, 'Instance Index'), sock(idx, 'Value', out=True))
    nb.set(sock(inst, 'Scale'), sock(sc, 'Value', out=True))
    if align_normal:
        nb.set(sock(inst, 'Rotation'), sock(dist, 'Rotation', out=True))
    # random spin about local Z and random tilt
    rx = nb.n('FunctionNodeRandomValue', data_type='FLOAT')
    sock(rx, 'Min').default_value = -tilt
    sock(rx, 'Max').default_value = tilt
    sock(rx, 'Seed').default_value = seed + 7
    ry = nb.n('FunctionNodeRandomValue', data_type='FLOAT')
    sock(ry, 'Min').default_value = -tilt
    sock(ry, 'Max').default_value = tilt
    sock(ry, 'Seed').default_value = seed + 11
    rz = nb.n('FunctionNodeRandomValue', data_type='FLOAT')
    sock(rz, 'Min').default_value = 0.0
    sock(rz, 'Max').default_value = 6.283
    sock(rz, 'Seed').default_value = seed + 13
    e = nb.n('ShaderNodeCombineXYZ')
    nb.set(e.inputs[0], sock(rx, 'Value', out=True))
    nb.set(e.inputs[1], sock(ry, 'Value', out=True))
    nb.set(e.inputs[2], sock(rz, 'Value', out=True))
    rot1 = nb.n('GeometryNodeRotateInstances')
    nb.set(sock(rot1, 'Instances'), sock(inst, 'Instances', out=True))
    nb.set(sock(rot1, 'Rotation'), nb.out(nb.n('FunctionNodeEulerToRotation', inputs={0: nb.out(e)})))
    sock(rot1, 'Local Space').default_value = True
    last = sock(rot1, 'Instances', out=True)
    if wind > 0:
        t = nb.out(nb.n('GeometryNodeInputSceneTime'), 'Seconds')
        tv = nb.n('ShaderNodeCombineXYZ')
        nb.set(tv.inputs[0], nb.m('MULTIPLY', t, wind_speed))
        nb.set(tv.inputs[1], nb.m('MULTIPLY', t, wind_speed * 0.6))
        nb.set(tv.inputs[2], nb.m('MULTIPLY', t, wind_speed * 0.15))
        ipos = nb.out(nb.n('GeometryNodeInputPosition'))
        q = nb.vm('ADD', nb.out(nb.vm('SCALE', ipos, scale=0.35)), nb.out(tv))
        nz = nb.n('ShaderNodeTexNoise', inputs={'Vector': nb.out(q), 'Scale': 1.0, 'Detail': 2.0})
        gust = nb.out(nz, 'Color')
        w = nb.vm('SUBTRACT', gust, (0.5, 0.5, 0.5))
        w = nb.vm('MULTIPLY', nb.out(w), (wind * 2, wind * 2, 0.0))
        rot2 = nb.n('GeometryNodeRotateInstances')
        nb.set(sock(rot2, 'Instances'), last)
        nb.set(sock(rot2, 'Rotation'), nb.out(nb.n('FunctionNodeEulerToRotation', inputs={0: nb.out(w)})))
        sock(rot2, 'Local Space').default_value = False
        nb.set(sock(rot2, 'Pivot Point'), nb.out(nb.n('GeometryNodeInputPosition')))
        last = sock(rot2, 'Instances', out=True)
    if keep_original:
        j = nb.n('GeometryNodeJoinGeometry')
        nb.set(j.inputs[0], last)
        nb.set(j.inputs[0], gi.outputs[0])
        nb.set(go.inputs[0], nb.out(j))
    else:
        nb.set(go.inputs[0], last)
    mod = target.modifiers.new(name, 'NODES')
    mod.node_group = tree
    return mod
