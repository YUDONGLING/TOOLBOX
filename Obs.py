def _AdaptCallback(ProgressCallback: callable) -> callable:
    '''
    Adapt the ProgressCallback to the ProgressCallback of OBS SDK.
    Document: https://support.huaweicloud.com/sdk-python-devg-obs/obs_22_0905.html
    '''
    if not ProgressCallback: return None

    def Callback(Consumed: int, Total: int, TotalSeconds: float):
        ProgressCallback(Consumed, Total)

    return Callback


def __EndPoint(Product: str = None, Region: str = None, Options: dict = None) -> str:
    '''
    Huawei Cloud OpenAPI EndPoint.
    '''
    try:    Product = Product.title()
    except: raise Exception('Invalid Product')

    try:    Region  = (Region or 'CN-NORTH-4').lower()
    except: raise Exception('Invalid Region')

    if not Options or not isinstance(Options, dict): Options = {}

    if Product == 'Obs':
        EndPoint = 'obs.{Region}.myhuaweicloud.com'.format(Region = Region)
        return '{Bucket}.{EndPoint}'.format(Bucket = Options.get('Obs.Bucket'), EndPoint = EndPoint) if Options.get('Obs.Bucket') else EndPoint

    raise Exception('Invalid Product')


def __Service(AK: str, SK: str, Region: str, STSToken: str = None, Timeout: int = None) -> object:
    '''
    Initiate an OBS Service Object.
    '''
    from obs import ObsClient

    Kwargs = {
        'access_key_id'    : AK,
        'secret_access_key': SK,
        'server'           : __EndPoint('Obs', Region),
        'security_token'   : STSToken,
        'is_secure'        : True
    }
    if Timeout is not None:
        Kwargs['timeout'] = Timeout

    return ObsClient(**Kwargs)


def __Bucket(AK: str, SK: str, Region: str, Bucket: str, Cname: str = None, STSToken: str = None, Timeout: int = None, SignatureNegotiation: bool = False) -> object:
    '''
    Initiate an OBS Bucket Object. \n
    The Endpoint Should Include BucketName when Given.
    '''
    from obs import ObsClient

    EndPoint = (Cname or __EndPoint('Obs', Region)).removeprefix('http://').removeprefix('https://').removeprefix('//').rstrip('/')
    if EndPoint.startswith('%s.obs.' % Bucket) and EndPoint.endswith('.myhuaweicloud.com'):
        EndPoint = EndPoint.removeprefix('%s.' % Bucket)

    Kwargs = {
        'access_key_id'    : AK,
        'secret_access_key': SK,
        'server'           : EndPoint,
        'security_token'   : STSToken,
        'is_secure'        : True,
        'is_cname'         : not (EndPoint.startswith('obs.') and EndPoint.endswith('.myhuaweicloud.com')),
        'is_signature_negotiation': SignatureNegotiation
    }
    if Timeout is not None:
        Kwargs['timeout'] = Timeout

    return ObsClient(**Kwargs)


def __Sign(AK: str, SK: str, Region: str, Bucket: str, Method: str, Url: str, STSToken: str = None, Expires: int = None, Version: str = None) -> str:
    '''
    Sign a URL for Bucket Operation or Object Operation, and Return a Signed URL Startswith '/'.
    '''
    raise NotImplementedError()


def SignUrl(Method: str, Key: str, Header: dict = None, Param: dict = None, Expires: int = 3600, Options: dict = None) -> dict:
    '''
    Sign a URL for Bucket Operation or Object Operation, and Return a Signed URL with Host.
    '''
    raise NotImplementedError()


def GetObject(Key: str = None, Url: str = None, Path: str = None, Header: dict = None, Param: dict = None, ProgressCallback: callable = None, Options: dict = None) -> dict:
    '''
    Get Object from OBS Bucket.
    '''
    raise NotImplementedError()


def MultiPartGetObject(Key: str, Path: str, Header: dict = None, Param: dict = None, ProgressCallback: callable = None, Options: dict = None) -> dict:
    '''
    Resumable Get Object from OBS Bucket (Multipart Download).
    '''
    raise NotImplementedError()


def PutObject(Key: str = None, Url: str = None, Path: str = None, Data: str = None, Header: dict = None, ProgressCallback: callable = None, Options: dict = None) -> dict:
    '''
    Put Object to OBS Bucket.
    '''
    import io
    import requests

    from obs import PutObjectHeader, SseKmsHeader

    if not __package__:
          from  Init import DotAccessDict, MergeDictionaries, OmitEmptyKey; from  Log import MakeErrorMessage; from  Oss import _ValidateAndInitEndPoint, _ExtractResponse, PutObject as _PutObject
    else: from .Init import DotAccessDict, MergeDictionaries, OmitEmptyKey; from .Log import MakeErrorMessage; from .Oss import _ValidateAndInitEndPoint, _ExtractResponse, PutObject as _PutObject

    DftOpts = {
        'Region'  : '',
        'Bucket'  : '',
        'Endpoint': None,
        'AK'      : '',
        'SK'      : '',
        'STSToken': None,
        'Timeout' : None
    }
    Options = MergeDictionaries(DftOpts, Options)

    Response = DotAccessDict({
        'Ec': 0, 'Em': '', 'Result': None
    })

    try:
        if Key is None and Url is None:
            raise Exception('Missing Required Parameter: Key or Url')

        if Path is None and Data is None:
            raise Exception('Missing Required Parameter: Path or Data')

        Options = _ValidateAndInitEndPoint(
            Options,
            RequireCheck      = Url is None,
            EndPointFunc      = __EndPoint,
            EndPointProduct   = 'Obs',
            EndPointBucketKey = 'Obs.Bucket'
        )

        Header  = requests.structures.CaseInsensitiveDict(Header or {})
    except Exception as Error:
        Response['Ec'] = 40000; Response['Em'] = MakeErrorMessage(Error, Code = Response['Ec']); return Response

    try:
        if Url is None:
            Bucket = __Bucket(
                AK       = Options.AK,
                SK       = Options.SK,
                Region   = Options.Region,
                Bucket   = Options.Bucket,
                Cname    = Options.Endpoint,
                STSToken = Options.STSToken,
                Timeout  = Options.Timeout
            )

            if isinstance(Data, str):
                Data = Data.encode('utf-8')
            if isinstance(Data, (bytes, bytearray)):
                Header.setdefault('Content-Length', len(Data))
                Data = io.BytesIO(Data)

            Kwargs = {
                'bucketName'      : Options.Bucket,
                'objectKey'       : Key.removeprefix('/'),
                'headers'         : PutObjectHeader(
                    contentLength = Header.get('Content-Length'),
                    md5           = Header.get('Content-MD5'),
                    sha256        = Header.get('X-Obs-Content-Sha256'),
                    contentType   = Header.get('Content-Type'),
                    storageClass  = Header.get('X-Obs-Storage-Class'),
                    sseHeader     = SseKmsHeader.getInstance(
                       key        = Header.get('X-Obs-Server-Side-Encryption-Kms-Key-Id'),
                       encryption = Header.get('X-Obs-Server-Side-Encryption')
                    ) if Header.get('X-Obs-Server-Side-Encryption') else None,
                    **OmitEmptyKey({'acl': Header.get('X-Obs-Acl')}, ['Acl'])
                ),
                'metadata'        : {Key[len('X-Obs-Meta-'):]: Value for Key, Value in Header.items() if Key.lower().startswith('x-obs-meta-')},
                'extensionHeaders': {Key: Header[Key] for Key in ('Cache-Control', 'Content-Disposition', 'Content-Encoding', 'Content-Language') if Header.get(Key) is not None},
                'progressCallback': _AdaptCallback(ProgressCallback)
            }

            try:
                Result = Bucket.putContent(content = Data, **Kwargs) if Data is not None else Bucket.putFile(file_path = Path, **Kwargs)
                if not 200 <= Result.status < 300:
                    raise Exception('<Response [%s]> %s: %s' % (Result.status, Result.errorCode, Result.errorMessage))

                Response['Result'] = Result
            finally:
                Bucket.close()
        else:
            Result = _PutObject(
                Key = Key, Url = Url, Path = Path, Data = Data, Header = OmitEmptyKey(Header, ['X-Obs-Acl']), ProgressCallback = ProgressCallback, Options = Options
            )

            if Result['Ec'] != 0:
                raise Exception(Result['Em'])

            Response['Result'] = requests.structures.CaseInsensitiveDict(_ExtractResponse(Result['Result']).headers)
    except Exception as Error:
        Response['Ec'] = 50000; Response['Em'] = MakeErrorMessage(Error, Code = Response['Ec']); return Response

    return Response


def FormPutObject(Key: str, Path: str, Header: dict = None, MultipartField: dict = None, ProgressCallback: callable = None, Options: dict = None) -> dict:
    '''
    Form Put Object to OBS Bucket. \n
    Hint! Only Support to use Signed Policy and Generate Signature is NOT Available.
    Document: https://support.huaweicloud.com/api-obs/obs_04_0081.html
    '''
    if not __package__:
          from  Init import OmitEmptyKey; from  Oss import FormPutObject as _FormPutObject
    else: from .Init import OmitEmptyKey; from .Oss import FormPutObject as _FormPutObject

    Options = dict(Options or {})
    Options.setdefault('Validate.EndPointFunc'     , __EndPoint)
    Options.setdefault('Validate.EndPointProduct'  , 'Obs')
    Options.setdefault('Validate.EndPointBucketKey', 'Obs.Bucket')

    return _FormPutObject(
        Key = Key, Path = Path, Header = OmitEmptyKey(Header, ['X-Obs-Acl']), MultipartField = OmitEmptyKey(MultipartField, ['Acl', 'X-Obs-Acl']), ProgressCallback = ProgressCallback, Options = Options
    )


def MultiPartPutObject(Key: str, Path: str, Header: dict = None, ProgressCallback: callable = None, Options: dict = None) -> dict:
    '''
    Resumable Put Object to OBS Bucket. (Multipart Upload)
    '''
    import os
    import requests

    from obs import UploadFileHeader, SseKmsHeader
    from obs.transfer import Operation, uploadOperation

    if not __package__:
          from  Init import DotAccessDict, MergeDictionaries, OmitEmptyKey; from  Log import MakeErrorMessage; from  Oss import _ValidateAndInitEndPoint
    else: from .Init import DotAccessDict, MergeDictionaries, OmitEmptyKey; from .Log import MakeErrorMessage; from .Oss import _ValidateAndInitEndPoint

    DftOpts = {
        'Region'  : '',
        'Bucket'  : '',
        'Endpoint': None,
        'AK'      : '',
        'SK'      : '',
        'STSToken': None,
        'Timeout' : None,

        'Resumable.Thread': 5,
        'Resumable.BlockSize': 10 * 1024 * 1024
    }
    Options = MergeDictionaries(DftOpts, Options)

    Response = DotAccessDict({
        'Ec': 0, 'Em': '', 'Result': None
    })

    try:
        Options = _ValidateAndInitEndPoint(
            Options,
            EndPointFunc      = __EndPoint,
            EndPointProduct   = 'Obs',
            EndPointBucketKey = 'Obs.Bucket'
        )

        Header  = requests.structures.CaseInsensitiveDict(Header or {})
    except Exception as Error:
        Response['Ec'] = 40000; Response['Em'] = MakeErrorMessage(Error, Code = Response['Ec']); return Response

    try:
        Bucket = __Bucket(
            AK       = Options.AK,
            SK       = Options.SK,
            Region   = Options.Region,
            Bucket   = Options.Bucket,
            Cname    = Options.Endpoint,
            STSToken = Options.STSToken,
            Timeout  = Options.Timeout
        )

        try:
            Upload = uploadOperation.__new__(uploadOperation)
            Operation.__init__(
                Upload,
                bucketName       = Options.Bucket,
                objectKey        = Key.removeprefix('/'),
                fileName         = str(Path),
                partSize         = Options['Resumable.BlockSize'],
                taskNum          = Options['Resumable.Thread'],
                enableCheckPoint = False,
                checkPointFile   = '',
                progressCallback = _AdaptCallback(ProgressCallback),
                obsClient        = Bucket
            )

            Upload.checkSum  = False
            Upload.metadata  = {Key[len('X-Obs-Meta-'):]: Value for Key, Value in Header.items() if Key.lower().startswith('x-obs-meta-')}
            Upload.headers   = UploadFileHeader(
                contentType  = Header.get('Content-Type'),
                storageClass = Header.get('X-Obs-Storage-Class'),
                sseHeader    = SseKmsHeader.getInstance(
                  key        = Header.get('X-Obs-Server-Side-Encryption-Kms-Key-Id'),
                  encryption = Header.get('X-Obs-Server-Side-Encryption')
                ) if Header.get('X-Obs-Server-Side-Encryption') else None,
                **OmitEmptyKey({'acl': Header.get('X-Obs-Acl')}, ['Acl'])
            )
            Upload.extensionHeaders = {Key: Header[Key] for Key in ('Cache-Control', 'Content-Disposition', 'Content-Encoding', 'Content-Language') if Header.get(Key) is not None}
            Upload.encoding_type    = None
            Upload.isAttachCrc64    = False
            Upload.size             = os.path.getsize(Upload.fileName)
            Upload.lastModified     = os.path.getmtime(Upload.fileName)
            Upload.total_parts      = 0
            Upload.reset_partSize()
            Upload._record          = {'bucketName': Upload.bucketName, 'objectKey': Upload.objectKey, 'uploadFile': Upload.fileName, 'partEtags': []}

            Result = Upload._upload()
            if not 200 <= Result.status < 300:
                raise Exception('<Response [%s]> %s: %s' % (Result.status, Result.errorCode, Result.errorMessage))

            Response['Result'] = Result
        finally:
            Bucket.close()
    except Exception as Error:
        Response['Ec'] = 50000; Response['Em'] = MakeErrorMessage(Error, Code = Response['Ec']); return Response

    return Response


def AppendObject(Key: str, Path: str = None, Data: str = None, Header: dict = None, ProgressCallback: callable = None, Options: dict = None) -> dict:
    '''
    Append Object to OBS Bucket. The Object Must be Appendable and The New Data will be Appended to the End of the Object.
    '''
    raise NotImplementedError()


def DeleteObject(Key: str | list, Header: dict = None, Param: dict = None, Options: dict = None) -> dict:
    '''
    Delete Object from OBS Bucket.
    '''
    raise NotImplementedError()
