import re

from project.errors.types.sanitize_error import SanitizeError


def grupos_siafi(dados):
    """Agrupa as linhas de natureza até o Total do mesmo PTRES/PI."""
    grupo = None
    ptres_atual = None

    for indice, (ptres, pi, natureza, _) in enumerate(
        dados.itertuples(index=False, name=None)
    ):
        if ptres:
            ptres_atual = ptres
        if pi:
            if grupo is None:
                grupo = {
                    'indice': indice,
                    'pi': pi,
                    'ptres': ptres_atual,
                    'elementos': [],
                }
            elif (grupo['pi'], grupo['ptres']) != (pi, ptres_atual):
                raise SanitizeError(f'Total não localizado para o PI {grupo["pi"]}.')

        if natureza == 'Total':
            if grupo is not None:
                grupo['total'] = indice
                yield grupo
                grupo = None
        elif re.fullmatch(r'\d{6}', natureza):
            if grupo is None:
                raise SanitizeError(f'Natureza sem PI na linha {indice + 1}: {natureza}')
            grupo['elementos'].append(indice)
        elif natureza:
            raise SanitizeError(f'Natureza não reconhecida no SIAFI: {natureza}')

    if grupo is not None:
        raise SanitizeError(f'Total não localizado para o PI {grupo["pi"]}.')
