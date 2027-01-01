import pulumi
import pulumi_aws as aws

bucket = aws.s3.Bucket("lab-bucket",
    tags={"Name": "pulumi-lab"}
)

uploaded_file = aws.s3.BucketObject("hello-file",
    bucket=bucket.id,
    key="hello.txt",
    content="Hello from Pulumi!",
    content_type="text/plain"
)

pulumi.export("bucket_name", bucket.id)
pulumi.export("bucket_arn", bucket.arn)





# 1. Włącza hosting strony WWW na buckecie
website = aws.s3.BucketWebsiteConfiguration("website",
    bucket=bucket.id,
    index_document=aws.s3.BucketWebsiteConfigurationIndexDocumentArgs(
        suffix="index.html"
    )
)

# 2. Wyłącza domyślną blokadę publicznego dostępu
pab = aws.s3.BucketPublicAccessBlock("public-access-block",
    bucket=bucket.id,
    block_public_acls=False,
    block_public_policy=False,
    ignore_public_acls=False,
    restrict_public_buckets=False
)

# 3. Pozwala każdemu czytać pliki z bucketa
policy_document = pulumi.Output.format(
    '{{"Version":"2012-10-17","Statement":[{{"Effect":"Allow","Principal":"*","Action":"s3:GetObject","Resource":"{0}/*"}}]}}',
    bucket.arn
)

aws.s3.BucketPolicy("bucket-policy",
    bucket=bucket.id,
    policy=policy_document,
    opts=pulumi.ResourceOptions(depends_on=[pab])
)

# 4. Strona główna
aws.s3.BucketObject("index-html",
    bucket=bucket.id,
    key="index.html",
    content="<h1>Hello from Pulumi!</h1>",
    content_type="text/html"
)

pulumi.export("website_url", website.website_endpoint)
