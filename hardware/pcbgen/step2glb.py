#!/usr/bin/env python3
"""STEP (coloured, KiCad export) -> GLB converter.

Requires OpenCascade (pip: cadquery-ocp); run it with an interpreter that has OCP
installed, not with KiCad's python:
    python step2glb.py girdi.step cikti.glb [sapma_mm]
"""
import sys

from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IFSelect import IFSelect_RetDone
from OCP.Message import Message_ProgressRange
from OCP.RWGltf import RWGltf_CafWriter
from OCP.RWMesh import RWMesh_CoordinateSystem
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.OCP.collections import IndexedDataMap_TCollection_AsciiString_TCollection_AsciiString as StrMap
from OCP.TCollection import TCollection_AsciiString, TCollection_ExtendedString
from OCP.OCP.collections import Sequence_TDF_Label as TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_DocumentTool


def main(src, dst, deflection=0.05):
    doc = TDocStd_Document(TCollection_ExtendedString('XmlOcaf'))
    rd = STEPCAFControl_Reader()
    rd.SetColorMode(True)
    rd.SetNameMode(True)
    if rd.ReadFile(src) != IFSelect_RetDone:
        sys.exit(f'cannot read STEP: {src}')
    rd.Transfer(doc)

    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    labels = TDF_LabelSequence()
    st.GetFreeShapes(labels)
    for i in range(1, labels.Length() + 1):
        shape = st.GetShape_s(labels.Value(i))
        BRepMesh_IncrementalMesh(shape, deflection, False, 0.3, True)

    w = RWGltf_CafWriter(TCollection_AsciiString(dst), True)  # True = GLB
    cs = w.ChangeCoordinateSystemConverter()
    cs.SetInputLengthUnit(0.001)                      # STEP mm
    cs.SetInputCoordinateSystem(RWMesh_CoordinateSystem.RWMesh_CoordinateSystem_Zup)
    ok = w.Perform(doc, StrMap(), Message_ProgressRange())
    if not ok:
        sys.exit('cannot write GLB')
    print(f'{dst} written')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.05)
