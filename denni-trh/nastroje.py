"""Co se stahuje: značka u zdroje -> klíč v aplikaci (stejný klíč je v trade.js)."""
UA = {'User-Agent': 'Mozilla/5.0 (compatible; denni-trh/1.0; osobni pouziti)'}
CNBC = {
    # indexy a fondy
    '.SPX': 'spx', '.NDX': 'ndx', '.DJI': 'dji', '.STOXX50E': 'sx5e', '.GDAXI': 'dax', '.FTSE': 'ftse', '.N225': 'n225',
    'EUNL-DE': 'etf', 'VWCE-DE': 'vwce', 'SXR8-DE': 'sxr8', 'IS3N-DE': 'is3n', 'EXSA-DE': 'exsa', 'XDWT-DE': 'xdwt', 'IQQH-DE': 'iqqh', 'EUNA-DE': 'euna', 'XEON-DE': 'xeon',
    # USA
    'AAPL': 'aapl', 'MSFT': 'msft', 'NVDA': 'nvda', 'GOOGL': 'googl', 'AMZN': 'amzn', 'META': 'meta', 'TSLA': 'tsla', 'AVGO': 'avgo', 'AMD': 'amd', 'INTC': 'intc', 'PLTR': 'pltr', 'NFLX': 'nflx', 'DIS': 'dis',
    'JPM': 'jpm', 'V': 'visa', 'BRK.B': 'brk', 'KO': 'ko', 'MCD': 'mcd', 'WMT': 'wmt', 'COST': 'cost', 'PG': 'pg', 'NKE': 'nke', 'JNJ': 'jnj', 'PFE': 'pfe', 'LLY': 'lly', 'XOM': 'xom', 'BA': 'ba', 'CAT': 'cat',
    'TSM': 'tsm', 'NVO': 'nvo',
    # Evropa
    'ASML-NL': 'asml', 'SAP-DE': 'sap', 'SIE-DE': 'sie', 'VOW3-DE': 'vow', 'BMW-DE': 'bmw', 'MBG-DE': 'mbg', 'ALV-DE': 'alv', 'DTE-DE': 'dte', 'IFX-DE': 'ifx', 'ADS-DE': 'ads', 'BAS-DE': 'bas', 'RHM-DE': 'rhm',
    'EOAN-DE': 'eoan', 'RWE-DE': 'rwe', 'MC-FR': 'mc', 'OR-FR': 'orl', 'AIR-FR': 'air', 'TTE-FR': 'tte', 'NESN-CH': 'nesn', 'NOVN-CH': 'novn', 'OMV-DE': 'omv',
    # stavebnictví
    'SGO-FR': 'sgo', 'KRX-IE': 'krx', 'HOLN-CH': 'holn', 'HEI-DE': 'hei', 'SIKA-CH': 'sika', 'WIB-DE': 'wie', 'GEBN-CH': 'gebn', 'CRH': 'crh', 'OC': 'oc', 'JCI': 'jci', 'SHW': 'shw', 'HD': 'hd', 'BLDR': 'bldr',
    # komodity a krypto
    'XAU=': 'gold', 'XAG=': 'silver', 'XPT=': 'plat', '@LCO.1': 'brent', '@NG.1': 'gas', '@HG.1': 'copper', 'BTC.CM=': 'btc', 'ETH.CM=': 'eth', 'SOL.CM=': 'sol',
    # jen k nahlédnutí
    'EUR=': 'eurusd', 'US10Y': 'us10y', 'DE10Y': 'de10y', '.VIX': 'vix'}
PSE = {'px': 'XC0009698371', 'cez': 'CZ0005112300', 'kb': 'CZ0008019106', 'erste': 'AT0000652011', 'moneta': 'CZ0008040318', 'vig': 'AT0000908504', 'colt': 'CZ0009008942', 'kofola': 'CZ0009000121', 'doosan': 'CZ1008000310', 'primoco': 'CZ0005135970'}
INFO = ('cnb', 'ecb', 'eurusd', 'us10y', 'de10y', 'vix')
